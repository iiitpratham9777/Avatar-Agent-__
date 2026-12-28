from __future__ import annotations
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field
import uuid


class EventType(str, Enum):
    SESSION_STARTED = "SESSION_STARTED"
    AVATAR_READY = "AVATAR_READY"
    USER_INPUT_RECEIVED = "USER_INPUT_RECEIVED"
    STT_COMPLETED = "STT_COMPLETED"
    INTENT_DETECTED = "INTENT_DETECTED"
    QUESTION_SELECTED = "QUESTION_SELECTED"
    ANSWER_EVALUATED = "ANSWER_EVALUATED"
    SKILL_UPDATED = "SKILL_UPDATED"
    PLAN_UPDATED = "PLAN_UPDATED"
    AVATAR_SPEAKING = "AVATAR_SPEAKING"
    AVATAR_STOPPED = "AVATAR_STOPPED"
    TTS_STARTED = "TTS_STARTED"
    TTS_COMPLETED = "TTS_COMPLETED"
    INTERRUPTION_DETECTED = "INTERRUPTION_DETECTED"
    SESSION_PAUSED = "SESSION_PAUSED"
    SESSION_RESUMED = "SESSION_RESUMED"
    SESSION_COMPLETED = "SESSION_COMPLETED"
    ERROR_OCCURRED = "ERROR_OCCURRED"
    STATE_CHANGED = "STATE_CHANGED"


class Event(BaseModel):
    event_type: EventType
    session_id: str
    turn_id: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    latency_ms: Optional[float] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


def new_turn_id() -> str:
    return str(uuid.uuid4())
