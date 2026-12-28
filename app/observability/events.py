from __future__ import annotations
from typing import Any, Optional
from app.models.events import Event, EventType


class EventLogger:
    """
    Append-only structured event log per session.
    Never logs raw audio.
    """

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.events: list[Event] = []

    def log(
        self,
        event_type: EventType,
        turn_id: Optional[str] = None,
        latency_ms: Optional[float] = None,
        **metadata: Any,
    ) -> Event:
        ev = Event(
            event_type=event_type,
            session_id=self.session_id,
            turn_id=turn_id,
            latency_ms=latency_ms,
            metadata=metadata,
        )
        self.events.append(ev)
        return ev
