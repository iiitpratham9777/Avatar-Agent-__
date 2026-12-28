from __future__ import annotations
from typing import Optional
from app.models.avatar import (
    AvatarEvent, AvatarEventType, AvatarState, AvatarEmotion,
)


def state_event(state: AvatarState) -> AvatarEvent:
    return AvatarEvent(type=AvatarEventType.STATE, state=state)


def expression_event(emotion: AvatarEmotion) -> AvatarEvent:
    return AvatarEvent(type=AvatarEventType.EXPRESSION, emotion=emotion)


def speak_event(text: str, emotion: AvatarEmotion, turn_id: Optional[str] = None) -> AvatarEvent:
    return AvatarEvent(
        type=AvatarEventType.SPEAK,
        text=text,
        emotion=emotion,
        turn_id=turn_id,
    )


def stop_event(turn_id: Optional[str] = None) -> AvatarEvent:
    return AvatarEvent(type=AvatarEventType.STOP, turn_id=turn_id)


def gesture_event(gesture: str) -> AvatarEvent:
    return AvatarEvent(type=AvatarEventType.GESTURE, gesture=gesture)


def ready_event() -> AvatarEvent:
    return AvatarEvent(type=AvatarEventType.READY)


def error_event(message: str = "") -> AvatarEvent:
    return AvatarEvent(type=AvatarEventType.ERROR, text=message)


def map_evaluation_to_avatar(evaluation) -> AvatarEmotion:
    """
    Deterministic mapping from Evaluation -> AvatarEmotion.
    LLM never invents arbitrary avatar commands.
    """
    score = getattr(evaluation, "overall_score", 0)
    if score >= 8:
        return AvatarEmotion.CELEBRATORY if score >= 9 else AvatarEmotion.CONFIDENT
    if score >= 6:
        return AvatarEmotion.ENCOURAGING
    if score >= 4:
        return AvatarEmotion.THOUGHTFUL
    return AvatarEmotion.SUPPORTIVE
