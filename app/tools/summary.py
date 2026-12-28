from __future__ import annotations
from app.models.evaluation import SummaryReport, PlanItem
from app.state.models import SessionState


def build_summary(state: SessionState) -> SummaryReport:
    scores = {k: round(v.score, 2) for k, v in state.skills.items()}
    sorted_skills = sorted(state.skills.values(), key=lambda s: s.score)

    strong = [s.skill for s in sorted_skills if s.score >= 0.65]
    weak = [s.skill for s in sorted_skills if s.score < 0.45]

    if not weak and sorted_skills:
        weak = [sorted_skills[0].skill]

    # Detect repeated mistakes (same missing_points appearing across evaluations)
    from collections import Counter
    mistake_counter: Counter = Counter()
    for q in state.question_history:
        if q.evaluation:
            for mp in q.evaluation.missing_points:
                mistake_counter[mp.strip().lower()] += 1
    repeated = [k for k, v in mistake_counter.items() if v >= 2]

    readiness = "ready"
    if len(weak) >= 2 or (sorted_skills and sorted_skills[0].score < 0.3):
        readiness = "needs_work"
    elif weak or len(strong) < 2:
        readiness = "nearly_ready"

    revision = []
    for topic in (weak or [s.skill for s in sorted_skills[:2]])[:3]:
        revision.append(PlanItem(topic=topic, minutes=10, priority="high",
                                 rationale="Weak area from session"))

    next_session = (
        f"20 min {weak[0]} + 10 min Evaluation + 10 min Mock Answers"
        if weak else
        "20 min System Design + 10 min Evaluation + 10 min Mock Answers"
    )

    spoken = _spoken_summary(readiness, strong, weak)

    return SummaryReport(
        readiness_level=readiness,
        strong_areas=strong[:5],
        weak_areas=weak[:5],
        questions_answered=len(state.question_history),
        repeated_mistakes=repeated[:5],
        topics_to_revise=[w for w in weak[:5]],
        recommended_next_session=next_session,
        revision_plan_30_min=revision,
        skill_snapshot=scores,
        spoken_summary=spoken,
    )


def _spoken_summary(readiness: str, strong: list[str], weak: list[str]) -> str:
    parts = []
    if readiness == "ready":
        parts.append("You're in good shape for this interview.")
    elif readiness == "nearly_ready":
        parts.append("You're close, but a couple of areas need polish.")
    else:
        parts.append("There's real work to do before you're interview-ready.")

    if strong:
        parts.append(f"Strong on {', '.join(strong[:3])}.")
    if weak:
        parts.append(f"Focus next on {', '.join(weak[:3])}.")

    return " ".join(parts)
