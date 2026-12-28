from __future__ import annotations
from typing import Optional, Callable, Awaitable, Any
import asyncio

from app.avatar.base import AvatarProvider
from app.models.avatar import AvatarState, AvatarEmotion, AvatarEvent


class BrowserAvatarProvider(AvatarProvider):
    """
    Provider that forwards events to the browser over WebSocket.
    The browser implements the actual rendering / TTS / lip-sync.
    """

    def __init__(self, sender: Callable[[dict], Awaitable[None]]):
        self._sender = sender

    async def _send(self, event: AvatarEvent):
        await self._sender(event.model_dump(mode="json"))

    async def speak(self, text: str, emotion: AvatarEmotion, turn_id: Optional[str] = None) -> None:
        await self._send(AvatarEvent(
            type="avatar.speak",
            text=text,
            emotion=emotion,
            turn_id=turn_id,
        ))

    async def stop(self, turn_id: Optional[str] = None) -> None:
        await self._send(AvatarEvent(type="avatar.stop", turn_id=turn_id))

    async def set_state(self, state: AvatarState) -> None:
        await self._send(AvatarEvent(type="avatar.state", state=state))

    async def set_expression(self, emotion: AvatarEmotion) -> None:
        await self._send(AvatarEvent(type="avatar.expression", emotion=emotion))

    async def animate(self, animation: str) -> None:
        await self._send(AvatarEvent(type="avatar.gesture", gesture=animation))

    async def emit(self, event: AvatarEvent) -> None:
        await self._send(event)
