import pytest
from app.memory.session import Session
from app.avatar.base import AvatarProvider
from app.agents.orchestrator import Orchestrator
from app.models.avatar import AvatarState


class FakeAvatar(AvatarProvider):
    def __init__(self):
        self.states = []
        self.spoken = []

    async def speak(self, text, emotion, turn_id=None):
        self.spoken.append(text)

    async def stop(self, turn_id=None):
        pass

    async def set_state(self, state):
        self.states.append(state)

    async def set_expression(self, emotion):
        pass

    async def animate(self, animation):
        pass

    async def emit(self, event):
        pass


@pytest.mark.asyncio
async def test_interruption_stops_speaking():
    session = Session("interrupt-test")
    avatar = FakeAvatar()
    orch = Orchestrator(session, avatar)

    t1 = orch.begin_turn()
    orch.cancel_turn(t1)
    assert orch.state.active_turn_id is None
