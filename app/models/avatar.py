from __future__ import annotations
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class AvatarState(str, Enum):
    IDLE = "IDLE"
    LISTENING = "LISTENING"
    THINKING = "THINKING"
    SPEAKING = "SPEAKING"
    EVALUATING = "EVALUATING"
    TEACHING = "TEACHING"
    CELEBRATING = "CELEBRATING"
    CONFUSED = "CONFUSED"
    ERROR = "ERROR"
    PAUSED = "PAUSED"


class AvatarEmotion(str, Enum):
    NEUTRAL = "neutral"
    CURIOUS = "curious"
    SUPPORTIVE = "supportive"
    ENCOURAGING = "encouraging"
    THOUGHTFUL = "thoughtful"
    CONFIDENT = "confident"
    CELEBRATORY = "celebratory"
    CONCERNED = "concerned"


class AvatarEventType(str, Enum):
    STATE = "avatar.state"
    EXPRESSION = "avatar.expression"
    GESTURE = "avatar.gesture"
    SPEAK = "avatar.speak"
    STOP = "avatar.stop"
    PAUSE = "avatar.pause"
    RESUME = "avatar.resume"
    ERROR = "avatar.error"
    READY = "avatar.ready"


class AvatarEvent(BaseModel):
    type: AvatarEventType
    text: Optional[str] = None
    state: Optional[AvatarState] = None
    emotion: Optional[AvatarEmotion] = None
    gesture: Optional[str] = None
    priority: str = "normal"
    turn_id: Optional[str] = None
