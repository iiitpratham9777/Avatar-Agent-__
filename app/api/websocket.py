from __future__ import annotations
import json
import uuid
import asyncio
from typing import Optional
from fastapi import WebSocket, WebSocketDisconnect

from app.memory.session import get_session_store
from app.avatar.provider import BrowserAvatarProvider
from app.agents.orchestrator import Orchestrator
from app.models.events import EventType, new_turn_id
from app.models.avatar import AvatarState, AvatarEvent


async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    store = get_session_store()

    session_id = ws.query_params.get("session_id") or str(uuid.uuid4())
    session = store.get(session_id)
    if session is None:
        session = store.create(session_id)

    async def send_json(payload: dict):
        try:
            await ws.send_text(json.dumps(payload))
        except Exception:
            pass

    avatar = BrowserAvatarProvider(send_json)
    orch = Orchestrator(session, avatar)
    turn_tasks: set[asyncio.Task] = set()

    async def run_turn(text: str, turn_id: str):
        try:
            await orch.handle_user_text(text, turn_id)
        finally:
            if orch.is_turn_current(turn_id):
                await send_json({"type": "turn.complete", "turn_id": turn_id})

    # Send initial avatar state
    await avatar.emit(AvatarEvent(type="avatar.state", state=AvatarState.IDLE))

    try:
        while True:
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue

            mtype = msg.get("type")

            if mtype == "user.text":
                text = msg.get("text", "").strip()
                if not text:
                    continue
                turn_id = orch.begin_turn()
                # Send turn acknowledgement
                await send_json({"type": "turn.begin", "turn_id": turn_id})
                task = asyncio.create_task(run_turn(text, turn_id))
                turn_tasks.add(task)
                task.add_done_callback(turn_tasks.discard)

            elif mtype == "user.interrupt":
                # Barge-in: cancel current turn
                if orch.state.active_turn_id:
                    orch.cancel_turn(orch.state.active_turn_id)
                    session.logger.log(
                        EventType.INTERRUPTION_DETECTED,
                        turn_id=orch.state.active_turn_id,
                    )
                await send_json({"type": "avatar.stop"})
                await avatar.set_state(AvatarState.LISTENING)

            elif mtype == "user.pause":
                if orch.state.state.value == "INTERVIEWING":
                    orch.machine.transition(orch.state.state.__class__.PAUSED)
                    session.logger.log(EventType.SESSION_PAUSED)
                    await send_json({"type": "session.paused"})

            elif mtype == "user.resume":
                if orch.state.state.value == "PAUSED":
                    orch.machine.transition(orch.state.state.__class__.INTERVIEWING)
                    session.logger.log(EventType.SESSION_RESUMED)
                    await send_json({"type": "session.resumed"})

            elif mtype == "user.end":
                turn_id = orch.begin_turn()
                await orch._end_interview(turn_id)
                await send_json({"type": "session.completed", "summary": session.state.summary})

            elif mtype == "user.restart":
                session = store.create(session_id)
                orch = Orchestrator(session, avatar)
                await send_json({"type": "session.restarted"})

            elif mtype == "dev.get_state":
                await send_json({
                    "type": "dev.state",
                    "session_id": session.session_id,
                    "state": orch.state.state.value,
                    "state_version": orch.state.state_version,
                    "turn_id": orch.state.active_turn_id,
                    "skills": {k: round(v.score, 2) for k, v in orch.state.skills.items()},
                    "asked_topics": orch.state.asked_topics,
                    "weak_topics": orch.state.weak_topics,
                    "llm_calls": orch.state.llm_calls,
                    "avg_turn_latency_ms": (
                        round(sum(orch.state.total_turn_latency_ms) /
                              len(orch.state.total_turn_latency_ms), 1)
                        if orch.state.total_turn_latency_ms else None
                    ),
                    "events_count": len(session.logger.events),
                })

            elif mtype == "dev.get_events":
                await send_json({
                    "type": "dev.events",
                    "events": [e.model_dump() for e in session.logger.events[-50:]],
                })

    except WebSocketDisconnect:
        for task in turn_tasks:
            task.cancel()
        session.touch()
    except Exception as e:
        try:
            await send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
