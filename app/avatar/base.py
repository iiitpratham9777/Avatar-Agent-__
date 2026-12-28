from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Optional
from app.models.avatar import AvatarState, AvatarEmotion, AvatarEvent


class AvatarProvider(ABC):
    """Abstraction layer — applications depend only on this interface."""

    @abstractmethod
    async def speak(self, text: str, emotion: AvatarEmotion, turn_id: Optional[str] = None) -> None: ...

    @abstractmethod
    async def stop(self, turn_id: Optional[str] = None) -> None: ...

    @abstractmethod
    async def set_state(self, state: AvatarState) -> None: ...

    @abstractmethod
    async def set_expression(self, emotion: AvatarEmotion) -> None: ...

    @abstractmethod
    async def animate(self, animation: str) -> None: ...

    @abstractmethod
    async def emit(self, event: AvatarEvent) -> None: ...
