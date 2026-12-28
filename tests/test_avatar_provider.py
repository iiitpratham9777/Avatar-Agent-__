import pytest
from app.avatar.provider import BrowserAvatarProvider
from app.models.avatar import AvatarState, AvatarEmotion


@pytest.mark.asyncio
async def test_provider_sends_speak():
    sent = []

    async def send(payload):
        sent.append(payload)

    provider = BrowserAvatarProvider(send)
    await provider.speak("hello", AvatarEmotion.NEUTRAL, "turn-1")
    assert sent[0]["type"] == "avatar.speak"
    assert sent[0]["text"] == "hello"


@pytest.mark.asyncio
async def test_provider_sends_state():
    sent = []

    async def send(payload):
        sent.append(payload)

    provider = BrowserAvatarProvider(send)
    await provider.set_state(AvatarState.LISTENING)
    assert sent[0]["type"] == "avatar.state"
    assert sent[0]["state"] == "LISTENING"
