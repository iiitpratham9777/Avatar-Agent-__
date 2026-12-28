from __future__ import annotations
import time
from typing import Optional
from app.state.models import SessionState
from app.state.machine import StateMachine
from app.observability.events import EventLogger


class Session:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.state = SessionState(session_id=session_id)
        self.machine = StateMachine(self.state)
        self.logger = EventLogger(session_id)
        self.created_at = time.time()
        self.last_activity = time.time()

    def touch(self):
        self.last_activity = time.time()


class SessionStore:
    """In-memory store. For production: replace with Redis."""

    def __init__(self, ttl_seconds: int = 3600):
        self._sessions: dict[str, Session] = {}
        self._ttl = ttl_seconds

    def create(self, session_id: str) -> Session:
        s = Session(session_id)
        self._sessions[session_id] = s
        return s

    def get(self, session_id: str) -> Optional[Session]:
        s = self._sessions.get(session_id)
        if s and (time.time() - s.last_activity) > self._ttl:
            del self._sessions[session_id]
            return None
        return s

    def delete(self, session_id: str):
        self._sessions.pop(session_id, None)

    def cleanup(self):
        now = time.time()
        stale = [k for k, v in self._sessions.items() if (now - v.last_activity) > self._ttl]
        for k in stale:
            del self._sessions[k]


_store: Optional[SessionStore] = None


def get_session_store() -> SessionStore:
    global _store
    if _store is None:
        _store = SessionStore()
    return _store
