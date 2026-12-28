from __future__ import annotations
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field

from app.models.user import UserProfile, SkillEstimate
from app.models.evaluation import Evaluation, PreparationPlan


class AgentState(str, Enum):
    IDLE = "IDLE"
    DISCOVERY = "DISCOVERY"
    PLANNING = "PLANNING"
    READY = "READY"
    INTERVIEWING = "INTERVIEWING"
    EVALUATING = "EVALUATING"
    TEACHING = "TEACHING"
    PRACTICING = "PRACTICING"
    RETESTING = "RETESTING"
    SUMMARY = "SUMMARY"
    PAUSED = "PAUSED"
    ERROR = "ERROR"


class QuestionRecord(BaseModel):
    id: str
    topic: str
    text: str
    difficulty: int = Field(ge=1, le=10)
    answer: Optional[str] = None
    evaluation: Optional[Evaluation] = None


class SessionState(BaseModel):
    session_id: str
    state: AgentState = AgentState.IDLE
    state_version: int = 0

    # Discovery
    discovery_answers: dict[str, str] = Field(default_factory=dict)
    discovery_complete: bool = False

    # Profile
    user: UserProfile = Field(default_factory=UserProfile)

    # Plan
    plan: Optional[PreparationPlan] = None
    planned_duration_minutes: int = 20
    session_start_ts: Optional[float] = None

    # Skills
    skills: dict[str, SkillEstimate] = Field(default_factory=dict)

    # Interview
    current_question: Optional[QuestionRecord] = None
    question_history: list[QuestionRecord] = Field(default_factory=list)
    asked_topics: list[str] = Field(default_factory=list)
    weak_topics: list[str] = Field(default_factory=list)
    strong_topics: list[str] = Field(default_factory=list)

    # Teaching loop
    teaching_context: Optional[str] = None  # topic being taught
    practice_question: Optional[QuestionRecord] = None
    retest_pending: bool = False

    # Language
    preferred_language: str = "hinglish"
    current_language: str = "hinglish"

    # Turn handling
    active_turn_id: Optional[str] = None
    pending_actions: list[str] = Field(default_factory=list)

    # Summary
    summary: Optional[dict] = None

    # Metrics
    llm_calls: int = 0
    total_turn_latency_ms: list[float] = Field(default_factory=list)
