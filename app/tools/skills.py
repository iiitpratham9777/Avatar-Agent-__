from __future__ import annotations
from app.models.user import SkillEstimate
from app.models.evaluation import Evaluation

# Bounded learning rates so estimates never swing unrealistically.
BASE_RATE = 0.06
MAX_DELTA = 0.12


def ensure_skills(state_skills: dict[str, SkillEstimate], skill_names: list[str]):
    for name in skill_names:
        if name not in state_skills:
            state_skills[name] = SkillEstimate(skill=name, score=0.35)


def update_skill_from_evaluation(
    skills: dict[str, SkillEstimate],
    topic: str,
    evaluation: Evaluation,
) -> float:
    """
    Update skill estimate based on evaluation. Returns applied delta.
    Uses bounded updates and confidence scaling by observations.
    """
    if topic not in skills:
        skills[topic] = SkillEstimate(skill=topic, score=0.35)

    est = skills[topic]
    # Map 0-10 -> -1..+1 roughly, centered at 5.5
    normalized = (evaluation.overall_score - 5.5) / 4.5
    confidence = 1.0 / (1.0 + 0.25 * est.observations)  # decays over time
    delta = max(-MAX_DELTA, min(MAX_DELTA, normalized * BASE_RATE * confidence))
    est.update(delta)
    return delta


def classify_topic(
    evaluation: Evaluation,
    weak_threshold: float = 5.0,
    strong_threshold: float = 7.5,
) -> str:
    if evaluation.overall_score < weak_threshold:
        return "weak"
    if evaluation.overall_score >= strong_threshold:
        return "strong"
    return "neutral"
