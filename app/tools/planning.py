from __future__ import annotations
from app.models.evaluation import PlanItem, PreparationPlan
from app.state.models import SessionState


def build_plan(state: SessionState, total_minutes: int) -> PreparationPlan:
    """
    Deterministic plan generation (fallback + baseline).
    LLM may refine but orchestrator validates.
    """
    target_role = (state.user.target_role or "AI Engineer").lower()

    priority_topics: list[str] = []
    if "ai" in target_role or "ml" in target_role:
        priority_topics = ["LLMs", "RAG", "Agents", "System Design", "Project Explanation"]
    elif "backend" in target_role:
        priority_topics = ["Python", "System Design", "Evaluation", "Project Explanation"]
    else:
        priority_topics = ["Project Explanation", "Python", "System Design", "Communication"]

    # Order by current weakness
    priority_topics.sort(key=lambda t: state.skills[t].score if t in state.skills else 0.35)

    items: list[PlanItem] = []

    # Reserve 20% for mock practice, while guaranteeing the final
    # plan allocates exactly `total_minutes`.
    mock_minutes = max(3, int(total_minutes * 0.2))
    topic_budget = max(0, total_minutes - mock_minutes)

    active_topics = priority_topics[:min(len(priority_topics), max(1, topic_budget // 3))]
    if not active_topics:
        active_topics = priority_topics[:1] or ["Project Explanation"]

    base = topic_budget // len(active_topics)
    remainder = topic_budget % len(active_topics)

    for i, topic in enumerate(active_topics):
        mins = base + (1 if i < remainder else 0)
        if mins <= 0:
            continue
        items.append(PlanItem(
            topic=topic,
            minutes=mins,
            priority="high" if i < 2 else "medium",
            rationale="Weak area identified" if (topic in state.skills and state.skills[topic].score < 0.5) else "Core topic",
        ))

    items.append(PlanItem(
        topic="Mock Interview",
        minutes=mock_minutes,
        priority="high",
        rationale="Practice under time pressure",
    ))

    note = f"Focus on {items[0].topic} first — it needs the most attention." if items else ""
    return PreparationPlan(total_minutes=total_minutes, items=items, focus_note=note)


def adapt_plan(state: SessionState, remaining_minutes: float) -> PreparationPlan:
    """Time-aware re-planning."""
    return build_plan(state, max(5, int(remaining_minutes)))
