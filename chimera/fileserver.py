"""A tiny HTTP file server, for staging tools onto targets (-s mode).

GET serves files from a directory; with uploads enabled, PUT/POST stores
the body back to disk. Handy as the delivery side of a `curl`/`wget` or
`certutil -urlcache` one-liner on the target.
"""
from __future__ import annotations

import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial

from . import ui


class _Handler(SimpleHTTPRequestHandler):
    allow_upload = False
    upload_dir = "."

    def log_message(self, fmt, *a):  # route logs through our ui
        ui.info(f"http {self.address_string()} {fmt % a}")

    def _store(self):
        if not self.allow_upload:
            self.send_error(403, "uploads disabled")
            return
        length = int(self.headers.get("Content-Length", 0))
        name = os.path.basename(self.path.lstrip("/")) or "upload.bin"
        dest = os.path.join(self.upload_dir, name)
        with open(dest, "wb") as f:
            remaining = length
            while remaining > 0:
                chunk = self.rfile.read(min(65536, remaining))
                if not chunk:
                    break
                f.write(chunk)
                remaining -= len(chunk)
        ui.good(f"received upload -> {dest} ({length} bytes)")
        self.send_response(201)
        self.end_headers()

    do_PUT = _store
    do_POST = _store


def serve(directory: str, host: str, port: int,
          allow_upload: bool = False, upload_dir: str | None = None) -> None:
    _Handler.allow_upload = allow_upload
    _Handler.upload_dir = upload_dir or directory
    handler = partial(_Handler, directory=directory)
    httpd = ThreadingHTTPServer((host, port), handler)
    ui.good(f"serving {directory} on http://{host}:{port}/  "
            f"(upload={'on' if allow_upload else 'off'})")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        ui.info("file server stopped")
        httpd.shutdown()


def local_interfaces() -> list[tuple[str, str]]:
    """Return [(iface, ip), ...] for IPv4, best-effort, stdlib only."""
    out: list[tuple[str, str]] = []
    try:
        import subprocess
        res = subprocess.run(["ip", "-o", "-4", "addr", "show"],
                             capture_output=True, text=True, timeout=5)
        for line in res.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 4:
                out.append((parts[1], parts[3].split("/")[0]))
    except Exception:  # noqa: BLE001
        pass
    if not out:
        import socket
        try:
            out.append(("hostname", socket.gethostbyname(socket.gethostname())))
        except OSError:
            out.append(("lo", "127.0.0.1"))
    return out
