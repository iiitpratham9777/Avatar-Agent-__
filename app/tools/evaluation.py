from __future__ import annotations
from app.models.evaluation import Evaluation


def validate_evaluation(data: dict) -> Evaluation:
    """
    Strict validation — reject malformed LLM output.
    """
    ev = Evaluation.model_validate(data)
    return ev


def fallback_evaluation(answer: str, topic: str) -> Evaluation:
    """Deterministic fallback when LLM output is unusable."""
    length = len(answer.strip())
    score = 5.0
    if length < 20:
        score = 2.0
    elif length < 80:
        score = 4.0
    elif length > 400:
        score = 6.5

    return Evaluation(
        overall_score=score,
        technical_correctness=score,
        relevance=score,
        completeness=score,
        clarity=score,
        reasoning=score,
        communication=score,
        strengths=["Answered the question"] if length > 10 else [],
        missing_points=["Could not evaluate deeply"] if length < 80 else [],
        technical_issues=[],
        next_action="CONTINUE",
        weakness_topic=topic,
    )
