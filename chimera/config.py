"""Static configuration and runtime paths."""
from __future__ import annotations

import os
from pathlib import Path

# The telnet escape byte (Ctrl-]) detaches from a live session back to the
# menu. Rarely produced by interactive shells, so it is a safe hotkey.
DETACH_KEY = b"\x1d"

DEFAULT_PORT = 4444
DEFAULT_HOST = "0.0.0.0"

# Remote working directory where uploaded tooling lands (Unix targets).
# /dev/shm is memory-backed and world-writable on most Linux hosts.
REMOTE_WORKDIR_UNIX = "/dev/shm/.chimera"
REMOTE_WORKDIR_WIN = r"C:\Windows\Temp\chimera"

# Number of recent output bytes kept per session so re-attaching shows
# what happened while you were away.
SCROLLBACK = 1 << 16  # 64 KiB

HOME = Path(os.path.expanduser("~")) / ".chimera"
LOG_DIR = HOME / "logs"
LOOT_DIR = HOME / "loot"       # files downloaded from targets
TOOLS_DIR = HOME / "tools"     # cached tooling for modules

for _d in (HOME, LOG_DIR, LOOT_DIR, TOOLS_DIR):
    _d.mkdir(parents=True, exist_ok=True)
