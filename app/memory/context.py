from __future__ import annotations
from typing import Any
from app.state.models import SessionState

# Skills tracked by the coaching model
DEFAULT_SKILLS = [
    "Python", "ML", "Deep Learning", "LLMs", "RAG",
    "Agents", "System Design", "Evaluation",
    "Communication", "Project Explanation",
]


def build_context(state: SessionState, focus: str = "") -> dict[str, Any]:
    """
    Compact structured context — never dump whole conversation/resume.
    """
    skills = {k: round(v.score, 2) for k, v in state.skills.items()}
    recent_questions = [
        {"topic": q.topic, "difficulty": q.difficulty, "score": (
            q.evaluation.overall_score if q.evaluation else None
        )}
        for q in state.question_history[-5:]
    ]
    return {
        "current_state": state.state.value,
        "target_role": state.user.target_role,
        "experience_level": state.user.experience_level,
        "current_language": state.current_language,
        "skills": skills,
        "weak_topics": state.weak_topics,
        "strong_topics": state.strong_topics,
        "recent_questions": recent_questions,
        "focus": focus,
        "projects": [p.model_dump() for p in state.user.projects[:3]],
        "remaining_minutes": None,  # filled by orchestrator
    }
