# Chimera

A multi-session reverse/bind shell handler. A `netcat` replacement in the
spirit of [penelope](https://github.com/brightio/penelope), written from
scratch for authorized penetration testing, CTF and lab work (OSCP / CPTS /
HTB style engagements).

Pure Python 3, zero dependencies, single process. It catches shells, turns
dumb ones into real PTYs automatically, juggles many sessions at once, logs
everything and moves files both ways over the shell channel.

---

## Why

Raw `nc -lvnp 4444` is fine until it is not: no job control, no tab
completion, Ctrl-C kills the whole session, one shell at a time, and the
manual `python -c 'import pty...'` + `stty raw -echo` dance every single
time. Chimera does all of that for you and stays out of the way.

## Features

- **Multi-session** — one listener, many shells, each with its own id, log
  and scrollback. Switch between them freely.
- **Automatic PTY upgrade** — on a Unix shell it probes the target for
  `python3`/`python`/`python2`/`script`, spawns a real PTY, sets
  `TERM=xterm-256color` and syncs your terminal size (and keeps syncing it
  on window resize via `SIGWINCH`).
- **Full interactive mode** — the shell behaves like a local terminal:
  arrow keys, history, Ctrl-C, tab completion on the target. Detach with
  **Ctrl-]** back to the console without killing the shell.
- **OS detection** — fingerprints Unix vs Windows on connect so it knows
  which upgrade path and file-transfer method to use.
- **File transfer** — `upload` / `download` over the existing shell channel
  (base64 on Unix, `certutil` on Windows). No second connection needed. Each
  transfer is size-verified.
- **Reverse-shell generator** — `payloads` prints a dozen ready one-liners
  (bash, sh/mkfifo, nc, python3, perl, php, ruby, socat, powershell) wired to
  your LHOST/LPORT.
- **Logging** — every byte of every session is written to
  `~/.chimera/logs/`, loot lands in `~/.chimera/loot/`.
- **Bind shells too** — `connect host port` to reach a shell that is
  listening on the target.
- **No emojis, no telemetry, no deps.** Just the standard library.

## Install

Nothing to install — clone and run:

```bash
git clone https://github.com/DarkMoonClub/chimera
cd chimera
./chimera.py            # or: python3 -m chimera
```

Optional, to get a `chimera` command on your `$PATH`:

```bash
pip install --user -e .
```

Requires Python 3.8+. The interactive PTY features are Linux/macOS only
(the console runs on Windows but without raw-mode interaction).

## Usage

Start a listener and drop into the console:

```bash
./chimera.py 4444              # listen on 0.0.0.0:4444
./chimera.py -p 4444 -H 10.0.0.5   # bind a specific address
./chimera.py -c 10.10.10.5:9001    # connect out to a bind shell
./chimera.py --payloads 10.10.14.5 4444   # just print one-liners and exit
```

Then, from the target, fire any payload from `payloads` at you. When the
shell lands it is auto-upgraded and registered:

```
chimera > payloads 10.10.14.5 4444
chimera > sessions
chimera > interact 1
```

### Console commands

| command | what it does |
|---|---|
| `listen [port] [host]` | start a listener (default `4444`/`0.0.0.0`) |
| `listeners` | show active listeners |
| `stop <port>` | stop a listener |
| `connect <host> <port>` | connect out to a bind shell |
| `sessions` / `ls` | list sessions |
| `interact <id>` / `i <id>` | attach to a session (detach: **Ctrl-]**) |
| `upgrade <id>` | force a PTY upgrade |
| `exec <id> <cmd...>` | run one command, print the output |
| `rename <id> <name>` | name a session |
| `upload <id> <local> [remote]` | push a file to the target |
| `download <id> <remote>` | pull a file into the loot dir |
| `kill <id>` / `kill all` | close sessions |
| `payloads [lhost] [lport]` / `rev` | print reverse-shell one-liners |
| `lhost [ip]` | show or set the LHOST used for payloads |
| `clear`, `exit` / `quit` | clear screen / leave |

Where an `<id>` is expected you can omit it to act on the current session.
Tab completion works on commands and session ids.

## Layout

```
chimera/
  __init__.py     version / package docstring
  cli.py          argparse entry point
  menu.py         the interactive console (readline loop, commands)
  manager.py      registry of sessions and listeners
  net.py          listeners, outbound connect, OS fingerprint
  session.py      one shell: reader thread, exec, PTY upgrade, transfer
  payloads.py     reverse-shell one-liner generator
  ui.py           colours, tags, banner
  config.py       paths and constants
```

## Legal

Chimera is for use only against systems you own or are explicitly authorized
to test (lab machines, CTF boxes, engagements with a signed scope).
Unauthorized access to computer systems is illegal. You are responsible for
how you use this tool.

## License

MIT. See [LICENSE](LICENSE).
