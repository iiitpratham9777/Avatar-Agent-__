from __future__ import annotations
from app.models.evaluation import PreparationPlan
from app.state.models import SessionState
from app.tools.planning import build_plan, adapt_plan


class PlannerAgent:
    """
    Generates and adapts preparation plans.
    Deterministic by default; LLM can be layered later.
    """

    def create_plan(self, state: SessionState, minutes: int) -> PreparationPlan:
        return build_plan(state, minutes)

    def adapt_plan(self, state: SessionState, remaining_minutes: float) -> PreparationPlan:
        return adapt_plan(state, remaining_minutes)
