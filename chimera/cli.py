"""Command-line entry point for Chimera."""
from __future__ import annotations

import argparse
import sys

from . import __version__, ui
from .menu import Console
from .payloads import print_payloads


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="chimera",
        description="Multi-session reverse/bind shell handler for "
                    "authorized pentesting, CTF and lab use.",
        epilog="Run with no arguments to open the console. Inside it, "
               "'help' lists everything.",
    )
    p.add_argument("port", nargs="?", type=int,
                   help="port to listen on immediately (shortcut for -p)")
    p.add_argument("-p", "--listen", type=int, metavar="PORT",
                   help="start a listener on PORT and open the console")
    p.add_argument("-H", "--host", default=None, metavar="ADDR",
                   help="bind address for the listener (default 0.0.0.0)")
    p.add_argument("-c", "--connect", metavar="HOST:PORT",
                   help="connect out to a bind shell and open the console")
    p.add_argument("--payloads", nargs=2, metavar=("LHOST", "LPORT"),
                   help="print reverse-shell one-liners and exit")
    p.add_argument("-V", "--version", action="version",
                   version=f"chimera {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.payloads:
        print_payloads(args.payloads[0], int(args.payloads[1]))
        return 0

    autolisten = args.listen if args.listen is not None else args.port
    autoconnect = None
    if args.connect:
        if ":" not in args.connect:
            ui.err("--connect expects HOST:PORT")
            return 2
        host, _, port = args.connect.rpartition(":")
        autoconnect = (host, int(port))

    console = Console()
    try:
        console.run(autolisten=autolisten,
                    autolisten_host=args.host,
                    autoconnect=autoconnect)
    except KeyboardInterrupt:
        ui.plain("")
    return 0


if __name__ == "__main__":
    sys.exit(main())
