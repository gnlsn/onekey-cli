"""Cross-platform stdlib clipboard helper that degrades gracefully."""

import shutil
import subprocess
import sys
from typing import Tuple


def _clipboard_commands():
    if sys.platform.startswith("win"):
        return [["clip"]]
    if sys.platform == "darwin":
        return [["pbcopy"]]
    return [
        ["wl-copy"],
        ["xclip", "-selection", "clipboard"],
        ["xsel", "--clipboard", "--input"],
    ]


def copy_text(text: str) -> Tuple[bool, str]:
    """Copy `text` to the system clipboard using available OS utilities.

    Returns (success, status_message). Never raises on missing tools or headless hosts.
    """
    payload = text.encode("utf-8")
    for cmd in _clipboard_commands():
        if shutil.which(cmd[0]) is None:
            continue
        try:
            proc = subprocess.run(
                cmd,
                input=payload,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=5,
                check=False,
            )
            if proc.returncode == 0:
                return True, f"Copied to clipboard using {cmd[0]}."
        except (OSError, subprocess.SubprocessError):
            continue
    return False, "Clipboard tool unavailable in this environment; printed text above instead."
