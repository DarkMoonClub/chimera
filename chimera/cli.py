"""Command-line entry point for Chimera."""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field

from . import __version__, ui
from .manager import SessionManager
from .menu import Console
from .payloads import print_payloads
from .fileserver import serve, local_interfaces


@dataclass
class Options:
    ports: list = field(default_factory=lambda: [4444])
    interface: str = "0.0.0.0"
    no_log: bool = False
    no_upgrade: bool = False
    keep_history: bool = False
    no_attach: bool = False
    single_session: bool = False
    max_sessions: int = 5
    menu: bool = False


def _parse_ports(spec: str) -> list[int]:
    out = []
    for part in spec.split(","):
        part = part.strip()
        if part:
            out.append(int(part))
    return out or [4444]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="chimera",
        description="Multi-session reverse/bind shell handler for "
                    "authorized pentesting, CTF and lab use.",
        epilog="With no options chimera listens on 4444 and auto-attaches "
               "the first shell. Inside the console, 'help' lists everything.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("args", nargs="*",
                   help="directory to serve with -s (default: cwd)")
    p.add_argument("-p", "--ports", default="4444", metavar="PORTS",
                   help="comma-separated ports to listen/connect/serve "
                        "(default 4444)")

    g = p.add_argument_group("reverse or bind shell")
    g.add_argument("-i", "--interface", default="0.0.0.0", metavar="ADDR",
                   help="local interface/IP to listen on (default 0.0.0.0)")
    g.add_argument("-c", "--connect", metavar="HOST",
                   help="connect out to a bind shell on HOST (uses -p)")

    h = p.add_argument_group("hints")
    h.add_argument("-a", "--payloads", action="store_true",
                   help="print sample reverse-shell payloads and exit")
    h.add_argument("-l", "--interfaces", action="store_true",
                   help="list local network interfaces and exit")

    m = p.add_argument_group("behaviour")
    m.add_argument("-M", "--menu", action="store_true",
                   help="start in the console instead of auto-attaching")
    m.add_argument("-C", "--no-attach", action="store_true",
                   help="do not auto-attach the first new session")
    m.add_argument("-U", "--no-upgrade", action="store_true",
                   help="disable automatic PTY upgrade")
    m.add_argument("-H", "--keep-history", action="store_true",
                   help="keep target shell history (do not null HISTFILE)")
    m.add_argument("-S", "--single-session", action="store_true",
                   help="accept only the first session")
    m.add_argument("-ms", "--max-sessions", type=int, default=5,
                   metavar="N", help="max sessions per host (0 = reject all)")
    m.add_argument("-L", "--no-log", action="store_true",
                   help="disable session log files")

    s = p.add_argument_group("file server")
    s.add_argument("-s", "--serve", action="store_true",
                   help="run an HTTP file server instead of a handler")
    s.add_argument("-u", "--upload", action="store_true",
                   help="allow uploads (PUT/POST) to the file server")

    p.add_argument("-v", "--version", action="version",
                   version=f"chimera {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    ns = build_parser().parse_args(argv)
    ports = _parse_ports(ns.ports)

    if ns.interfaces:
        for iface, ip in local_interfaces():
            ui.plain(f"  {iface:<12} {ip}")
        return 0

    if ns.payloads:
        for port in ports:
            print_payloads(_best_lhost(ns.interface), port)
        return 0

    if ns.serve:
        directory = ns.args[0] if ns.args else "."
        host = ns.interface
        serve(directory, host, ports[0], allow_upload=ns.upload)
        return 0

    opts = Options(ports=ports, interface=ns.interface, no_log=ns.no_log,
                   no_upgrade=ns.no_upgrade, keep_history=ns.keep_history,
                   no_attach=ns.no_attach, single_session=ns.single_session,
                   max_sessions=ns.max_sessions, menu=ns.menu)

    mgr = SessionManager(options=opts)
    console = Console(mgr)
    autoconnect = (ns.connect, ports[0]) if ns.connect else None
    try:
        console.run(autoconnect=autoconnect)
    except KeyboardInterrupt:
        ui.plain("")
    return 0


def _best_lhost(interface: str) -> str:
    if interface and interface != "0.0.0.0":
        return interface
    from .menu import _lan_ip
    return _lan_ip()


if __name__ == "__main__":
    sys.exit(main())
