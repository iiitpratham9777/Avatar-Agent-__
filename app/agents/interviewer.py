from __future__ import annotations
import uuid
from typing import Optional
from app.state.models import SessionState, QuestionRecord
from app.tools.questions import (
    select_next_topic, choose_difficulty,
    seed_question_for, QUESTION_BANK, has_project_context,
)


class InterviewerAgent:
    """
    Deterministic question selection + project-specific questioning.
    LLM augmentation is optional; curated bank guarantees reliability.
    """

    def next_question(self, state: SessionState) -> QuestionRecord:
        topic = select_next_topic(state)
        difficulty = choose_difficulty(
            state.skills[topic].score if topic in state.skills else 0.35
        )
        return self._question_for_topic(state, topic, difficulty)

    def practice_question_for(self, state: SessionState, topic: str) -> QuestionRecord:
        # Slightly easier than assessment difficulty — practice should be accessible
        difficulty = max(2, choose_difficulty(
            state.skills[topic].score if topic in state.skills else 0.35
        ) - 1)
        return self._question_for_topic(state, topic, difficulty, suffix=" (practice)")

    def retest_question_for(self, state: SessionState, topic: str) -> QuestionRecord:
        # Slightly harder than practice to confirm learning
        difficulty = min(10, choose_difficulty(
            state.skills[topic].score if topic in state.skills else 0.35
        ) + 1)
        return self._question_for_topic(state, topic, difficulty, suffix=" (retest)")

    def _question_for_topic(
        self, state: SessionState, topic: str, difficulty: int, suffix: str = ""
    ) -> QuestionRecord:
        # If we have project context and topic relates to projects, personalize
        if has_project_context(state) and topic in ("Project Explanation", "RAG", "Agents"):
            project = state.user.projects[0]
            tech = project.technologies[0] if project.technologies else "your stack"
            text = (
                f"Your project '{project.name}' uses {tech}. "
                f"Why did you choose this approach, and how would you improve it?"
            )
            return QuestionRecord(
                id=str(uuid.uuid4()),
                topic=topic,
                text=text + suffix,
                difficulty=difficulty,
            )

        q = seed_question_for(state, topic, difficulty)
        q.text = q.text + suffix
        return q

    def build_followup(self, state: SessionState, last_question: QuestionRecord) -> Optional[str]:
        # Simple deterministic follow-up based on topic
        followups = {
            "RAG": "How did you evaluate retrieval quality?",
            "Agents": "How do you prevent loops or runaway tool calls?",
            "System Design": "What's your biggest bottleneck at scale?",
        }
        return followups.get(last_question.topic)
