"""Test clipboard selection without a graphical session."""

import os
import unittest
from unittest.mock import patch

from forge_ci.clipboard import clipboard_command, copy


class ClipboardTest(unittest.TestCase):
    def test_platforms(self) -> None:
        cases = [
            ("android", {}, ["termux-clipboard-set"]),
            ("linux", {"WAYLAND_DISPLAY": "wayland-0"}, ["wl-copy"]),
            ("linux", {"DISPLAY": ":0"}, ["xclip", "-selection", "clipboard"]),
            ("darwin", {}, ["pbcopy"]),
            ("win32", {}, ["clip.exe"]),
            ("linux", {"WSL_DISTRO_NAME": "Ubuntu"}, ["clip.exe"]),
            ("linux", {}, None),
        ]
        for platform, environment, expected in cases:
            with (
                self.subTest(platform=platform, environment=environment),
                patch.dict(os.environ, environment, clear=True),
                patch("forge_ci.clipboard.sys.platform", platform),
                patch("forge_ci.clipboard.shutil.which", side_effect=lambda name: name),
            ):
                self.assertEqual(clipboard_command(), expected)

    def test_unavailable(self) -> None:
        with patch("forge_ci.clipboard.clipboard_command", return_value=None):
            self.assertFalse(copy(b"log"))
