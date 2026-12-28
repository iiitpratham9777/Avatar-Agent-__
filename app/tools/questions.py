from __future__ import annotations
import uuid
from typing import Optional
from app.state.models import SessionState, QuestionRecord

# Curated bank — used by the deterministic fallback + seed selection.
QUESTION_BANK: dict[str, list[dict]] = {
    "RAG": [
        {"text": "Explain how a RAG pipeline works end-to-end.", "difficulty": 4},
        {"text": "Why might you choose ChromaDB over FAISS for a small prototype?", "difficulty": 6},
        {"text": "How do you evaluate retrieval quality in a RAG system?", "difficulty": 7},
        {"text": "What happens when retrieved chunks are irrelevant? How do you mitigate?", "difficulty": 8},
    ],
    "Agents": [
        {"text": "What is the difference between an LLM application and an agentic system?", "difficulty": 4},
        {"text": "How do you prevent an agent from looping forever?", "difficulty": 6},
        {"text": "How would you design tool-call validation for an agent?", "difficulty": 8},
    ],
    "System Design": [
        {"text": "Design a URL shortener. Walk me through the components.", "difficulty": 5},
        {"text": "How would you scale a real-time chat app to 100k concurrent users?", "difficulty": 7},
        {"text": "Design a rate limiter for a public API.", "difficulty": 6},
    ],
    "LLMs": [
        {"text": "What is the difference between fine-tuning and prompt engineering?", "difficulty": 5},
        {"text": "Explain temperature and top-p in sampling.", "difficulty": 6},
    ],
    "ML": [
        {"text": "Explain overfitting and how you detect it.", "difficulty": 4},
        {"text": "Bias-variance tradeoff in one minute.", "difficulty": 5},
    ],
    "Deep Learning": [
        {"text": "Why do we use activation functions?", "difficulty": 4},
        {"text": "Explain attention in transformers.", "difficulty": 7},
    ],
    "Python": [
        {"text": "What is the difference between a list and a tuple?", "difficulty": 2},
        {"text": "Explain the GIL and its implications.", "difficulty": 6},
    ],
    "Evaluation": [
        {"text": "How do you evaluate an LLM application?", "difficulty": 5},
        {"text": "What is the difference between precision and recall?", "difficulty": 4},
    ],
    "Communication": [
        {"text": "Explain your most complex project in 60 seconds.", "difficulty": 4},
        {"text": "How do you explain a technical tradeoff to a non-technical stakeholder?", "difficulty": 5},
    ],
    "Project Explanation": [
        {"text": "Walk me through the architecture of your recent project.", "difficulty": 5},
        {"text": "What would you change about your project with more time?", "difficulty": 6},
    ],
}


def select_next_topic(state: SessionState) -> str:
    """
    Deterministic adaptive topic selection.
    Prioritizes weak topics, respects time pressure, avoids repetition.
    """
    if not state.skills:
        return "Project Explanation"

    remaining = state.planned_duration_minutes
    recent = state.asked_topics[-3:]

    # Sort skills by score ascending (weakest first)
    ranked = sorted(state.skills.values(), key=lambda s: s.score)

    for est in ranked:
        topic = est.skill
        if topic in recent:
            continue
        # If time is very short, only focus on weakest 2
        if remaining <= 5 and est.score > 0.6:
            continue
        return topic

    # Fallback: pick weakest regardless of recent
    return ranked[0].skill


def choose_difficulty(skill_score: float) -> int:
    """Adaptive difficulty based on current estimate."""
    if skill_score < 0.35:
        return 3
    if skill_score < 0.55:
        return 5
    if skill_score < 0.75:
        return 7
    return 9


def seed_question_for(state: SessionState, topic: str, difficulty: int) -> QuestionRecord:
    """Pick from curated bank matching topic + closest difficulty."""
    bank = QUESTION_BANK.get(topic)
    if not bank:
        return QuestionRecord(
            id=str(uuid.uuid4()),
            topic=topic,
            text=f"Tell me about your experience with {topic}.",
            difficulty=difficulty,
        )
    best = min(bank, key=lambda q: abs(q["difficulty"] - difficulty))
    return QuestionRecord(
        id=str(uuid.uuid4()),
        topic=topic,
        text=best["text"],
        difficulty=best["difficulty"],
    )


def has_project_context(state: SessionState) -> bool:
    return bool(state.user.projects)
