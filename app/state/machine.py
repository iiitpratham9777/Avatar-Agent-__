from __future__ import annotations
from typing import Callable, Optional
import time

from app.state.models import SessionState, AgentState
from app.state.transitions import can_transition, InvalidTransition


class StateMachine:
    """
    Deterministic state machine.
    The LLM never mutates state directly — the orchestrator calls `transition()`.
    """

    def __init__(self, session: SessionState):
        self.session = session
        self._listeners: list[Callable[[AgentState, AgentState], None]] = []

    def on_transition(self, fn: Callable[[AgentState, AgentState], None]):
        self._listeners.append(fn)

    def transition(self, target: AgentState) -> AgentState:
        current = self.session.state
        if target == current:
            return current
        if not can_transition(current, target):
            raise InvalidTransition(f"{current.value} -> {target.value} not allowed")

        self.session.state = target
        self.session.state_version += 1

        if target == AgentState.INTERVIEWING and self.session.session_start_ts is None:
            self.session.session_start_ts = time.time()

        for fn in self._listeners:
            fn(current, target)

        return target

    def bump_version(self):
        self.session.state_version += 1

    def remaining_minutes(self) -> float:
        if self.session.session_start_ts is None:
            return float(self.session.planned_duration_minutes)
        elapsed = (time.time() - self.session.session_start_ts) / 60.0
        return max(0.0, self.session.planned_duration_minutes - elapsed)
