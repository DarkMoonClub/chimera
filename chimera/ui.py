"""Terminal output helpers: colours, tags and the banner.

No emojis (industrial look). Colour is auto-disabled when stdout is not a
TTY or when the env var NO_COLOR / CHIMERA_NO_COLOR is set.
"""
from __future__ import annotations

import os
import sys
import threading

_LOCK = threading.Lock()


def _color_enabled() -> bool:
    if os.environ.get("NO_COLOR") or os.environ.get("CHIMERA_NO_COLOR"):
        return False
    return sys.stdout.isatty()


_ON = _color_enabled()


class C:
    RESET = "\033[0m" if _ON else ""
    BOLD = "\033[1m" if _ON else ""
    DIM = "\033[2m" if _ON else ""
    RED = "\033[31m" if _ON else ""
    GREEN = "\033[32m" if _ON else ""
    YELLOW = "\033[33m" if _ON else ""
    BLUE = "\033[34m" if _ON else ""
    MAGENTA = "\033[35m" if _ON else ""
    CYAN = "\033[36m" if _ON else ""
    GREY = "\033[90m" if _ON else ""


def _emit(stream, text: str) -> None:
    with _LOCK:
        stream.write(text + "\n")
        stream.flush()


def info(msg: str) -> None:
    _emit(sys.stdout, f"{C.BLUE}[*]{C.RESET} {msg}")


def good(msg: str) -> None:
    _emit(sys.stdout, f"{C.GREEN}[+]{C.RESET} {msg}")


def warn(msg: str) -> None:
    _emit(sys.stdout, f"{C.YELLOW}[!]{C.RESET} {msg}")


def err(msg: str) -> None:
    _emit(sys.stderr, f"{C.RED}[-]{C.RESET} {msg}")


def plain(msg: str = "") -> None:
    _emit(sys.stdout, msg)


def prompt_str() -> str:
    return f"{C.BOLD}{C.MAGENTA}chimera{C.RESET} {C.GREY}>{C.RESET} "


BANNER = rf"""{C.MAGENTA}{C.BOLD}
   _____ _     _
  / ____| |   (_)
 | |    | |__  _ _ __ ___   ___ _ __ __ _
 | |    | '_ \| | '_ ` _ \ / _ \ '__/ _` |
 | |____| | | | | | | | | |  __/ | | (_| |
  \_____|_| |_|_|_| |_| |_|\___|_|  \__,_|
{C.RESET}{C.GREY} multi-session shell handler  v{{ver}}{C.RESET}
"""


def banner(version: str) -> None:
    plain(BANNER.format(ver=version))
