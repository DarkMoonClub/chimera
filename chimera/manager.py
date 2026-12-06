"""Registry of live sessions and listeners.

The manager is the single source of truth the menu, the listeners and the
individual sessions all talk to. Every mutation is guarded by one lock so
reader threads, accept loops and the menu thread never corrupt the maps.
"""
from __future__ import annotations

import threading

from . import ui


class SessionManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.sessions: dict[int, "object"] = {}   # id -> Session
        self.listeners: dict[int, "object"] = {}   # port -> Listener
        self.active_id: int | None = None          # last session interacted
        # When a raw interactive loop owns the terminal we hold back the
        # chatty connection notices so they do not scribble on the PTY.
        self.quiet = False

    # ------------------------------------------------------------------ #
    # sessions                                                           #
    # ------------------------------------------------------------------ #
    def register(self, sess) -> None:
        with self._lock:
            self.sessions[sess.id] = sess
            self.active_id = sess.id

    def on_session_death(self, sess) -> None:
        with self._lock:
            present = self.sessions.get(sess.id) is sess
        if present and not self.quiet:
            ui.warn(f"session {sess.id} ({sess.peer[0]}:{sess.peer[1]}) closed")

    def get(self, sid: int):
        with self._lock:
            return self.sessions.get(sid)

    def resolve(self, token: str | None):
        """Resolve a session from a user token, falling back to active."""
        if token is None or token == "":
            return self.get(self.active_id) if self.active_id else None
        try:
            return self.get(int(token))
        except ValueError:
            # Allow matching by name.
            with self._lock:
                for s in self.sessions.values():
                    if s.name == token:
                        return s
            return None

    def all(self) -> list:
        with self._lock:
            return sorted(self.sessions.values(), key=lambda s: s.id)

    def alive(self) -> list:
        return [s for s in self.all() if s.alive]

    def remove_dead(self) -> int:
        with self._lock:
            dead = [sid for sid, s in self.sessions.items() if not s.alive]
            for sid in dead:
                del self.sessions[sid]
            if self.active_id in dead:
                self.active_id = None
        return len(dead)

    def kill(self, sid: int) -> bool:
        sess = self.get(sid)
        if not sess:
            return False
        sess.kill()
        with self._lock:
            self.sessions.pop(sid, None)
            if self.active_id == sid:
                self.active_id = None
        return True

    # ------------------------------------------------------------------ #
    # listeners                                                          #
    # ------------------------------------------------------------------ #
    def add_listener(self, listener) -> None:
        with self._lock:
            self.listeners[listener.port] = listener

    def get_listener(self, port: int):
        with self._lock:
            return self.listeners.get(port)

    def all_listeners(self) -> list:
        with self._lock:
            return sorted(self.listeners.values(), key=lambda x: x.port)

    def stop_listener(self, port: int) -> bool:
        with self._lock:
            listener = self.listeners.pop(port, None)
        if not listener:
            return False
        listener.stop()
        return True

    def shutdown(self) -> None:
        for listener in self.all_listeners():
            listener.stop()
        for sess in self.all():
            if sess.alive:
                sess.kill()
