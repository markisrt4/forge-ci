"""Copy diagnostic text using the available platform clipboard."""

import base64
import os
import shutil
import subprocess
import sys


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


def main() -> int:
    """Copy standard input to the current session clipboard."""
    if copy(sys.stdin.buffer.read()):
        return 0
    print("Clipboard unavailable; original input is unchanged.", file=sys.stderr)
    return 1
