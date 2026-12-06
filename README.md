# Chimera

A multi-session reverse/bind shell handler. A `netcat` replacement in the
spirit of [penelope](https://github.com/brightio/penelope), written from
scratch for authorized penetration testing, CTF and lab work (OSCP / CPTS /
HTB style engagements).

Pure Python 3, zero dependencies, single process. It catches shells,
fingerprints the target as Unix or Windows, turns dumb Unix shells into real
PTYs automatically, juggles many sessions at once, ships post-exploitation
tooling to the target, moves files both ways over the shell channel and logs
everything.

---

## Why

Raw `nc -lvnp 4444` is fine until it is not: no job control, no tab
completion, Ctrl-C kills the whole session, one shell at a time, and the
manual `python -c 'import pty...'` + `stty raw -echo` dance every single
time. Chimera does all of that for you and stays out of the way.

## Features

- **Catch and stabilise in one step.** On connect it fingerprints the OS,
  and on a Unix shell it auto-spawns a PTY (`python3`/`python`/`python2`/
  `script`), sets `TERM`, nulls `HISTFILE` and syncs your terminal size
  (and keeps syncing it on resize via `SIGWINCH`). By default it then
  **auto-attaches** the first shell, so you land in a full interactive
  terminal the moment the callback arrives.
- **Multi-session.** One listener, many shells, each with its own id, log,
  scrollback and remote working directory. Switch freely; detach with
  **Ctrl-]** without killing the shell.
- **Uploads that behave like evil-winrm.** `upload rubeus.exe` drops the
  file in the shell's **current directory**. `cd` on the target moves that
  directory; a relative remote path follows it; an absolute path is honoured;
  an `http(s)://`/`ftp://` source is fetched and relayed.
- **Post-exploitation modules.** `run <module>` ships and runs common tooling
  (PEASS-ng, LSE, potatoes, Mimikatz/LaZagne, PowerView/SharpHound/GhostPack,
  Chisel/Ligolo, PANIX, UAC, …). Noisy scanners run in the background on the
  target and their output is pulled back automatically.
- **File transfer** over the existing shell channel (base64 on Unix,
  `certutil` on Windows), size-verified. Plus a built-in HTTP file server.
- **Reverse-shell generator** wired to your LHOST/LPORT, and a `spawn` command
  to pop a second shell from an existing session.
- **Logging** of every session to `~/.chimera/`; loot and cached tools kept
  there too.

## Install

Clone and run with no install:

```bash
git clone https://github.com/DarkMoonClub/chimera
cd chimera
./chimera.py            # or: python3 -m chimera
```

Or install it so `chimera` is on your `$PATH` everywhere (editable, so your
edits to the repo take effect immediately):

```bash
pipx install -e .       # recommended
# or:  pip install --user -e .
```

Then from anywhere:

```bash
chimera -p 4444
```

Requires Python 3.8+. Interactive PTY features are Linux/macOS only (the
console runs on Windows, without raw-mode interaction).

## Usage

```bash
chimera                      # listen on 4444, auto-attach the first shell
chimera -p 4444              # same, explicit port
chimera -p 4444,5555,9001    # several listeners at once
chimera -i 10.10.14.5 -p 443 # bind a specific interface
chimera -c 10.10.10.5 -p 9001  # connect out to a bind shell
chimera -M                   # start in the console (no auto-attach)
chimera -a -p 4444           # just print reverse-shell one-liners
chimera -l                   # list local interfaces (find your tun0)
chimera -s -p 8000 ./loot    # HTTP file server for staging tools
```

Catch a shell by firing any line from `payloads` at your listener. It is
stabilised and you are dropped straight into it. **Ctrl-]** returns you to
the console.

### Console commands

**Sessions**

| command | what it does |
|---|---|
| `sessions` / `ls` | list sessions |
| `interact <id>` / `i <id>` | attach to a session (detach: **Ctrl-]**) |
| `use <id>` | select the active session without attaching |
| `rename <id> <name>` | name a session |
| `kill <id>` / `kill all` | close sessions |
| `upgrade <id>` | force a PTY upgrade |

**On the target**

| command | what it does |
|---|---|
| `exec <id> <cmd...>` | run one command, print its output |
| `run <module> [args]` | run a post-ex module (see `modules`) |
| `modules` | list the post-ex modules |
| `script <file\|url>` | run a local/remote script in memory, print output |
| `spawn [port]` | spawn another shell from the target to a listener |
| `cd [path]` | show/change the remote working dir (used for transfers) |

**Files**

| command | what it does |
|---|---|
| `upload <local\|url> [remote]` | push a file; defaults to the remote cwd |
| `download <remote> [local]` | pull a file into the loot dir |
| `open <remote>` | download a remote file and open it locally |
| `lcd [path]` | show/change the local working dir |
| `dir` | open the loot folder locally |

**Listeners & misc**

| command | what it does |
|---|---|
| `listen [port] [host]` | start a listener (default `4444`/`0.0.0.0`) |
| `listeners` / `stop <port>` | show / stop listeners |
| `connect <host> <port>` | connect out to a bind shell |
| `serve [dir] [port]` | start an HTTP file server (uploads on) |
| `payloads [lhost] [lport]` / `rev` | print reverse-shell one-liners |
| `interfaces` | list local network interfaces |
| `SET [lhost\|lport] [val]` | show/set defaults |
| `history`, `reset`, `clear`, `exit` | console housekeeping |

Where an `<id>` is expected you can omit it to act on the current session.
Tab completion works on commands, module names and session ids.

### Modules (`run <name>`)

| category | module | what it does |
|---|---|---|
| Privilege Escalation | `upload_privesc_scripts` | Upload linpeas/lse/deepce/pspy (Unix) or winpeas/powerup/privesccheck/fullpowers/enablealltokenprivs (Windows) |
| | `peass_ng` | Run the latest PEASS-ng in the background |
| | `lse` | Run linux-smart-enumeration in the background |
| | `linuxexploitsuggester` | Run linux-exploit-suggester in the background |
| | `traitor` | Upload Traitor |
| | `upload_local_exploits` | Upload DirtyPipe and PwnKit |
| | `upload_potato` | Upload GodPotato, SigmaPotato, PrintSpoofer |
| Credential Dumping | `upload_credump_scripts` | Upload Mimikatz, LaZagne, Snaffler, SharpWeb |
| Active Directory | `upload_ad_scripts` | Upload PowerView, SharpHound, GhostPack (Rubeus/Certify/Seatbelt), adPEAS |
| Pivoting | `ligolo` | Upload the Ligolo-ng agent |
| | `chisel` | Upload Chisel |
| | `ngrok` | Set up a TCP tunnel through ngrok |
| Forensics | `uac` | Collect forensic artifacts with UAC in the background |
| | `linux_procmemdump <pid>` | Dump process memory in the background (needs root) |
| Persistence | `panix` | Upload PANIX |
| Misc | `meterpreter [lport]` | Generate + upload a Meterpreter payload |
| | `cleanup` | Remove the files you uploaded to the target |

Downloaded tools are cached under `~/.chimera/tools`; the pinned release
versions live at the top of `chimera/modules.py` — bump them when they go
stale.

### Command-line options

| option | meaning |
|---|---|
| `-p, --ports PORTS` | comma-separated ports to listen/connect/serve (default 4444) |
| `-i, --interface ADDR` | local interface/IP to listen on (default 0.0.0.0) |
| `-c, --connect HOST` | connect out to a bind shell on HOST (uses `-p`) |
| `-a, --payloads` | print sample reverse-shell payloads and exit |
| `-l, --interfaces` | list local network interfaces and exit |
| `-M, --menu` | start in the console instead of auto-attaching |
| `-C, --no-attach` | do not auto-attach the first new session |
| `-U, --no-upgrade` | disable automatic PTY upgrade |
| `-H, --keep-history` | keep target shell history (do not null HISTFILE) |
| `-S, --single-session` | accept only the first session |
| `-ms, --max-sessions N` | max sessions per host (0 = reject all) |
| `-L, --no-log` | disable session log files |
| `-s, --serve` | run an HTTP file server instead of a handler |
| `-u, --upload` | allow uploads (PUT/POST) to the file server |
| `-v, --version` | print version and exit |

## Layout

```
chimera/
  cli.py          argparse entry point + options
  menu.py         the interactive console (readline loop, commands)
  manager.py      registry of sessions and listeners, session policy
  net.py          listeners, outbound connect, OS fingerprint
  session.py      one shell: reader thread, exec, PTY upgrade, transfer, cwd
  modules.py      post-ex module registry + downloadable tool catalog
  fileserver.py   HTTP file server + interface listing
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
