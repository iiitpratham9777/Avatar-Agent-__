import pytest
from app.memory.session import Session
from app.avatar.base import AvatarProvider
from app.agents.orchestrator import Orchestrator
from app.models.avatar import AvatarState, AvatarEmotion, AvatarEvent


class FakeAvatar(AvatarProvider):
    def __init__(self):
        self.events = []

    async def speak(self, text, emotion, turn_id=None):
        self.events.append(("speak", text, emotion, turn_id))

    async def stop(self, turn_id=None):
        self.events.append(("stop", turn_id))

    async def set_state(self, state):
        self.events.append(("state", state))

    async def set_expression(self, emotion):
        self.events.append(("expression", emotion))

    async def animate(self, animation):
        self.events.append(("animate", animation))

    async def emit(self, event):
        self.events.append(("emit", event))


def test_stale_turn_discarded():
    session = Session("test-turn")
    avatar = FakeAvatar()
    orch = Orchestrator(session, avatar)

    t1 = orch.begin_turn()
    orch.state.active_turn_id = t2 = "newer-turn"

    # t1 is stale now
    assert not orch.is_turn_current(t1)
    assert orch.is_turn_current(t2)


def test_cancel_turn():
    session = Session("test-cancel")
    avatar = FakeAvatar()
    orch = Orchestrator(session, avatar)

    t1 = orch.begin_turn()
    orch.cancel_turn(t1)
    assert orch.state.active_turn_id is None


@pytest.mark.asyncio
async def test_first_discovery_turn_uses_valid_transitions():
    session = Session("test-discovery")
    avatar = FakeAvatar()
    orch = Orchestrator(session, avatar)

    turn_id = orch.begin_turn()
    await orch.handle_user_text(
        "Mera kal AI Engineer interview hai aur mere paas 60 minutes hain.",
        turn_id,
    )

    assert orch.state.state.value == "READY"
    assert orch.state.planned_duration_minutes == 60
