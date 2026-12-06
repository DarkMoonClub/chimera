"""The Chimera console: a readline-backed command loop over the manager."""
from __future__ import annotations

import atexit
import os
import shlex
from pathlib import Path

from . import config, ui
from .ui import C
from .manager import SessionManager
from .net import Listener, connect
from .payloads import print_payloads

try:
    import readline
except ImportError:  # pragma: no cover - windows without pyreadline
    readline = None

_HIST = config.HOME / "history"

_COMMANDS = [
    "help", "listen", "listeners", "stop", "connect", "sessions", "ls",
    "interact", "i", "upgrade", "exec", "rename", "kill", "upload",
    "download", "payloads", "rev", "lhost", "clear", "exit", "quit",
]


def _lan_ip() -> str:
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.10.10.10", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


class Console:
    def __init__(self, manager: SessionManager | None = None) -> None:
        self.mgr = manager or SessionManager()
        self.lhost = _lan_ip()
        self.running = True

    # ------------------------------------------------------------------ #
    # readline setup                                                     #
    # ------------------------------------------------------------------ #
    def _setup_readline(self) -> None:
        if not readline:
            return
        try:
            readline.read_history_file(_HIST)
        except (OSError, FileNotFoundError):
            pass
        readline.set_history_length(2000)
        atexit.register(self._save_history)
        readline.parse_and_bind("tab: complete")
        readline.set_completer(self._complete)
        try:
            readline.set_completer_delims(" \t\n")
        except Exception:  # noqa: BLE001
            pass

    def _save_history(self) -> None:
        if readline:
            try:
                readline.write_history_file(_HIST)
            except OSError:
                pass

    def _complete(self, text: str, state: int):
        buf = readline.get_line_buffer() if readline else ""
        if " " not in buf.strip():
            opts = [c for c in _COMMANDS if c.startswith(text)]
        else:
            # Complete session ids for the second token.
            opts = [str(s.id) for s in self.mgr.alive()
                    if str(s.id).startswith(text)]
        return opts[state] if state < len(opts) else None

    # ------------------------------------------------------------------ #
    # main loop                                                          #
    # ------------------------------------------------------------------ #
    def run(self, autolisten: int | None = None, autolisten_host: str | None = None,
            autoconnect: tuple[str, int] | None = None) -> None:
        ui.banner(config_version())
        self._setup_readline()
        if autolisten is not None:
            self.cmd_listen([str(autolisten)]
                            + ([autolisten_host] if autolisten_host else []))
        if autoconnect is not None:
            self.cmd_connect([autoconnect[0], str(autoconnect[1])])
        ui.info(f"lhost {C.BOLD}{self.lhost}{C.RESET}  |  "
                f"type {C.BOLD}help{C.RESET} for commands")
        while self.running:
            try:
                line = input(ui.prompt_str())
            except EOFError:
                ui.plain("")
                break
            except KeyboardInterrupt:
                ui.plain("")
                continue
            line = line.strip()
            if not line:
                continue
            try:
                parts = shlex.split(line)
            except ValueError:
                parts = line.split()
            self.dispatch(parts[0], parts[1:])
        self.mgr.shutdown()
        ui.info("bye")

    def dispatch(self, cmd: str, args: list[str]) -> None:
        fn = {
            "help": self.cmd_help, "?": self.cmd_help,
            "listen": self.cmd_listen, "l": self.cmd_listen,
            "listeners": self.cmd_listeners,
            "stop": self.cmd_stop,
            "connect": self.cmd_connect,
            "sessions": self.cmd_sessions, "ls": self.cmd_sessions,
            "interact": self.cmd_interact, "i": self.cmd_interact,
            "upgrade": self.cmd_upgrade,
            "exec": self.cmd_exec, "x": self.cmd_exec,
            "rename": self.cmd_rename,
            "kill": self.cmd_kill,
            "upload": self.cmd_upload, "put": self.cmd_upload,
            "download": self.cmd_download, "get": self.cmd_download,
            "payloads": self.cmd_payloads, "rev": self.cmd_payloads,
            "lhost": self.cmd_lhost,
            "clear": self.cmd_clear,
            "exit": self.cmd_exit, "quit": self.cmd_exit, "q": self.cmd_exit,
        }.get(cmd)
        if not fn:
            ui.err(f"unknown command: {cmd}  (try 'help')")
            return
        try:
            fn(args)
        except Exception as exc:  # noqa: BLE001
            ui.err(f"{cmd}: {exc}")

    # ------------------------------------------------------------------ #
    # commands                                                           #
    # ------------------------------------------------------------------ #
    def cmd_help(self, args: list[str]) -> None:
        rows = [
            ("listen [port] [host]", "start a listener (default 4444/0.0.0.0)"),
            ("listeners", "show active listeners"),
            ("stop <port>", "stop a listener"),
            ("connect <host> <port>", "connect out to a bind shell"),
            ("sessions | ls", "list sessions"),
            ("interact <id> | i <id>", "attach to a session (detach: Ctrl-])"),
            ("upgrade <id>", "force-upgrade a session to a full PTY"),
            ("exec <id> <cmd...>", "run one command, print the output"),
            ("rename <id> <name>", "give a session a friendly name"),
            ("upload <id> <local> [remote]", "push a file to the target"),
            ("download <id> <remote>", "pull a file into the loot dir"),
            ("kill <id>", "close a session"),
            ("payloads [lhost] [lport] | rev", "print reverse-shell one-liners"),
            ("lhost [ip]", "show or set the lhost used for payloads"),
            ("clear", "clear the screen"),
            ("exit | quit", "shut everything down and leave"),
        ]
        ui.plain(f"\n{C.BOLD}commands{C.RESET}")
        ui.plain(f"{C.GREY}{'-' * 64}{C.RESET}")
        for name, desc in rows:
            ui.plain(f"  {C.CYAN}{name:<32}{C.RESET}{C.DIM}{desc}{C.RESET}")
        ui.plain(f"{C.GREY}{'-' * 64}{C.RESET}")
        ui.plain(f"{C.DIM}session id may be omitted where there is a current "
                 f"one; logs: {config.LOG_DIR}{C.RESET}\n")

    def cmd_listen(self, args: list[str]) -> None:
        port = int(args[0]) if args else config.DEFAULT_PORT
        host = args[1] if len(args) > 1 else config.DEFAULT_HOST
        if self.mgr.get_listener(port):
            ui.warn(f"already listening on port {port}")
            return
        listener = Listener(host, port, self.mgr, auto_upgrade=True)
        if listener.start():
            self.mgr.add_listener(listener)

    def cmd_listeners(self, args: list[str]) -> None:
        ls = self.mgr.all_listeners()
        if not ls:
            ui.info("no active listeners")
            return
        for x in ls:
            state = "up" if x.running else "down"
            ui.plain(f"  {C.GREEN}{x.host}:{x.port}{C.RESET}  {C.DIM}{state}{C.RESET}")

    def cmd_stop(self, args: list[str]) -> None:
        if not args:
            ui.err("usage: stop <port>")
            return
        port = int(args[0])
        if self.mgr.stop_listener(port):
            ui.good(f"stopped listener on {port}")
        else:
            ui.err(f"no listener on port {port}")

    def cmd_connect(self, args: list[str]) -> None:
        if len(args) < 2:
            ui.err("usage: connect <host> <port>")
            return
        connect(args[0], int(args[1]), self.mgr, auto_upgrade=True)

    def cmd_sessions(self, args: list[str]) -> None:
        self.mgr.remove_dead()
        sessions = self.mgr.all()
        if not sessions:
            ui.info("no sessions yet")
            return
        ui.plain(f"\n{C.BOLD}  id  state peer                 os      tty  name"
                 f"{C.RESET}")
        ui.plain(f"{C.GREY}  {'-' * 62}{C.RESET}")
        for s in sessions:
            mark = f"{C.GREEN}*{C.RESET}" if s.id == self.mgr.active_id else " "
            ui.plain(f"{mark} {s.describe()}")
        ui.plain("")

    def cmd_interact(self, args: list[str]) -> None:
        sess = self.mgr.resolve(args[0] if args else None)
        if not sess:
            ui.err("no such session (see 'sessions')")
            return
        self.mgr.active_id = sess.id
        self.mgr.quiet = True
        try:
            sess.interact()
        finally:
            self.mgr.quiet = False

    def cmd_upgrade(self, args: list[str]) -> None:
        sess = self.mgr.resolve(args[0] if args else None)
        if not sess:
            ui.err("no such session")
            return
        sess.upgrade(verbose=True)

    def cmd_exec(self, args: list[str]) -> None:
        if not args:
            ui.err("usage: exec <id> <cmd...>")
            return
        sess = self.mgr.resolve(args[0])
        rest = args[1:]
        if sess is None:
            # Maybe the id was omitted; use the active session.
            sess = self.mgr.resolve(None)
            rest = args
        if not sess:
            ui.err("no such session")
            return
        out = sess.exec_cmd(" ".join(rest))
        ui.plain(out.decode(errors="replace").rstrip())

    def cmd_rename(self, args: list[str]) -> None:
        if len(args) < 2:
            ui.err("usage: rename <id> <name>")
            return
        sess = self.mgr.resolve(args[0])
        if not sess:
            ui.err("no such session")
            return
        sess.name = args[1]
        ui.good(f"session {sess.id} is now '{sess.name}'")

    def cmd_kill(self, args: list[str]) -> None:
        if not args:
            ui.err("usage: kill <id>")
            return
        if args[0] == "all":
            for s in self.mgr.alive():
                self.mgr.kill(s.id)
            ui.good("killed all sessions")
            return
        if self.mgr.kill(int(args[0])):
            ui.good(f"killed session {args[0]}")
        else:
            ui.err("no such session")

    def cmd_upload(self, args: list[str]) -> None:
        if len(args) < 2:
            ui.err("usage: upload <id> <local> [remote]")
            return
        sess = self.mgr.resolve(args[0])
        if not sess:
            ui.err("no such session")
            return
        remote = args[2] if len(args) > 2 else None
        sess.upload(Path(args[1]), remote)

    def cmd_download(self, args: list[str]) -> None:
        if len(args) < 2:
            ui.err("usage: download <id> <remote>")
            return
        sess = self.mgr.resolve(args[0])
        if not sess:
            ui.err("no such session")
            return
        sess.download(args[1])

    def cmd_payloads(self, args: list[str]) -> None:
        lhost = args[0] if args else self.lhost
        lport = int(args[1]) if len(args) > 1 else (
            self.mgr.all_listeners()[0].port if self.mgr.all_listeners()
            else config.DEFAULT_PORT)
        print_payloads(lhost, lport)

    def cmd_lhost(self, args: list[str]) -> None:
        if args:
            self.lhost = args[0]
            ui.good(f"lhost set to {self.lhost}")
        else:
            ui.info(f"lhost {self.lhost}")

    def cmd_clear(self, args: list[str]) -> None:
        os.system("cls" if os.name == "nt" else "clear")

    def cmd_exit(self, args: list[str]) -> None:
        self.running = False


def config_version() -> str:
    from . import __version__
    return __version__
