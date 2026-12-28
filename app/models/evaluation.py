from __future__ import annotations
from typing import Literal
from pydantic import BaseModel, Field


class Evaluation(BaseModel):
    overall_score: float = Field(ge=0, le=10)
    technical_correctness: float = Field(ge=0, le=10)
    relevance: float = Field(ge=0, le=10)
    completeness: float = Field(ge=0, le=10)
    clarity: float = Field(ge=0, le=10)
    reasoning: float = Field(ge=0, le=10)
    communication: float = Field(ge=0, le=10)

    strengths: list[str] = Field(default_factory=list)
    missing_points: list[str] = Field(default_factory=list)
    technical_issues: list[str] = Field(default_factory=list)

    next_action: Literal["CONTINUE", "TEACH", "PRACTICE", "RETEST"] = "CONTINUE"
    weakness_topic: str = ""


class PlanItem(BaseModel):
    topic: str
    minutes: int = Field(ge=1)
    priority: Literal["high", "medium", "low"] = "medium"
    rationale: str = ""


class PreparationPlan(BaseModel):
    total_minutes: int
    items: list[PlanItem]
    focus_note: str = ""


class SummaryReport(BaseModel):
    readiness_level: Literal["ready", "nearly_ready", "needs_work"]
    strong_areas: list[str] = Field(default_factory=list)
    weak_areas: list[str] = Field(default_factory=list)
    questions_answered: int = 0
    repeated_mistakes: list[str] = Field(default_factory=list)
    topics_to_revise: list[str] = Field(default_factory=list)
    recommended_next_session: str = ""
    revision_plan_30_min: list[PlanItem] = Field(default_factory=list)
    skill_snapshot: dict[str, float] = Field(default_factory=dict)
    spoken_summary: str = ""
