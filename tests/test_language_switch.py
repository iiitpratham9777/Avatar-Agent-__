import pytest
from app.memory.session import Session
from app.avatar.base import AvatarProvider
from app.agents.orchestrator import Orchestrator


class FakeAvatar(AvatarProvider):
    async def speak(self, text, emotion, turn_id=None): pass
    async def stop(self, turn_id=None): pass
    async def set_state(self, state): pass
    async def set_expression(self, emotion): pass
    async def animate(self, animation): pass
    async def emit(self, event): pass


@pytest.mark.asyncio
async def test_language_switch_to_english():
    session = Session("lang-test")
    orch = Orchestrator(session, FakeAvatar())
    await orch._detect_language_switch("Explain this in English.")
    assert orch.state.current_language == "english"


@pytest.mark.asyncio
async def test_language_switch_to_hindi():
    session = Session("lang-test-2")
    orch = Orchestrator(session, FakeAvatar())
    await orch._detect_language_switch("Ab Hindi mein explain kar.")
    assert orch.state.current_language == "hindi"
