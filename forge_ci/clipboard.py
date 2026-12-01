"""Copy diagnostic text using the available platform clipboard."""

import argparse
import base64
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
from pathlib import Path


def clipboard_command() -> list[str] | None:
    """Return the available clipboard command for the current session."""
    candidates: list[list[str]] = []
    if (
        sys.platform == "android"
        or os.environ.get("TERMUX_VERSION")
        or os.environ.get("PREFIX", "").endswith("/com.termux/files/usr")
    ):
        candidates.append(["termux-clipboard-set"])
    if os.environ.get("WAYLAND_DISPLAY"):
        candidates.append(["wl-copy"])
    if os.environ.get("DISPLAY"):
        candidates.extend(
            [["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]]
        )
    if sys.platform == "darwin":
        candidates.append(["pbcopy"])
    if sys.platform == "win32" or os.environ.get("WSL_DISTRO_NAME"):
        candidates.extend([["clip.exe"], ["clip"]])
    for command in candidates:
        if shutil.which(command[0]):
            return command
    return None


def summarize(data: bytes) -> bytes:
    """Condense complete successful pytest runs; preserve all uncertain diagnostics."""
    try:
        value = data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    lines = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", value).splitlines()
    outcome = re.compile(
        r"^(?:=+\s*)?\d+ (?:passed|failed|skipped|error[s]?|xfailed|xpassed|deselected)"
        r".*\bin \d+(?:\.\d+)?s(?:\s*=+)?$"
    )
    # Only remove known pytest boilerplate from complete runs. Unknown lines
    # (including tracebacks, setup failures and other tools) remain intact.
    progress = re.compile(r"^\S+\.py\s+[.sSxX]+\s+\[\s*\d+%\]$")
    verbose_progress = re.compile(
        r"^\S+\.py::\S+\s+(?:PASSED|SKIPPED|XFAIL)\s+\[\s*\d+%\]$"
    )
    result: list[str] = []
    pending: list[str] = []
    for line in lines:
        if re.fullmatch(r"=+ test session starts =+", line):
            result.extend(pending)
            pending = [line]
        elif pending:
            pending.append(line)
            if outcome.fullmatch(line):
                result.extend(
                    item
                    for item in pending
                    if not (
                        progress.fullmatch(item)
                        or verbose_progress.fullmatch(item)
                        or re.fullmatch(r"=+ test session starts =+", item)
                        or item.startswith(
                            (
                                "platform ",
                                "rootdir: ",
                                "configfile: ",
                                "testpaths: ",
                                "plugins: ",
                                "collected ",
                            )
                        )
                    )
                )
                pending = []
        else:
            result.append(line)
    result.extend(pending)
    if not any(outcome.fullmatch(line) for line in lines):
        return data
    return ("\n".join(result) + "\n").encode("utf-8")


def copy(data: bytes) -> bool:
    """Copy bytes without turning clipboard failure into a quality failure."""
    command = clipboard_command()
    if command is None:
        if not os.environ.get("SSH_CONNECTION") or len(data) > 75000:
            return False
        try:
            with open("/dev/tty", "wb") as terminal:
                terminal.write(b"\x1b]52;c;" + base64.b64encode(data) + b"\x07")
            return True
        except OSError:
            return False
    try:
        return (
            subprocess.run(
                command,
                input=data,
                timeout=5,
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            ).returncode
            == 0
        )
    except (OSError, subprocess.TimeoutExpired):
        return False


def redirected_file() -> str | None:
    """Return a reusable stdin filename when the platform exposes one."""
    try:
        if not stat.S_ISREG(os.fstat(sys.stdin.fileno()).st_mode):
            return None
        path = os.readlink(f"/proc/self/fd/{sys.stdin.fileno()}")
        if os.path.isabs(path) and os.path.isfile(path):
            return path
    except (OSError, ValueError):
        pass
    return None


def main() -> int:
    """Copy a file or standard input and report the capture on stderr."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("filename", nargs="?", type=Path)
    parser.add_argument("--full", action="store_true", help="Copy unfiltered input")
    args = parser.parse_args()
    source = str(args.filename) if args.filename is not None else redirected_file()
    try:
        data = (
            args.filename.read_bytes()
            if args.filename is not None
            else sys.stdin.buffer.read()
        )
    except OSError as exc:
        print(f"Cannot read clipboard input: {exc}", file=sys.stderr)
        return 1
    if not args.full:
        data = summarize(data)
    if copy(data):
        lines = data.count(b"\n") + int(bool(data) and not data.endswith(b"\n"))
        print(f"{lines:,} lines captured to the clipboard.", file=sys.stderr)
        if source is not None:
            print(
                f"To copy full log: forge-clipboard --full < {shlex.quote(source)}",
                file=sys.stderr,
            )
        return 0
    print("Clipboard unavailable; original input is unchanged.", file=sys.stderr)
    return 1
