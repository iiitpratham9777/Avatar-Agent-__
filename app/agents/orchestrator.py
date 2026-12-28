from __future__ import annotations
import time
import uuid
from typing import Optional, Awaitable, Callable

from app.state.models import SessionState, AgentState, QuestionRecord
from app.state.machine import StateMachine
from app.models.events import EventType, new_turn_id
from app.models.avatar import AvatarState, AvatarEmotion
from app.models.evaluation import Evaluation, PreparationPlan
from app.avatar.base import AvatarProvider
from app.avatar.events import (
    map_evaluation_to_avatar, speak_event, state_event, expression_event,
)
from app.agents.planner import PlannerAgent
from app.agents.interviewer import InterviewerAgent
from app.agents.evaluator import EvaluatorAgent
from app.memory.context import build_context, DEFAULT_SKILLS
from app.tools.skills import (
    ensure_skills, update_skill_from_evaluation, classify_topic,
)
from app.tools.summary import build_summary
from app.memory.session import Session


class Orchestrator:
    """
    Deterministic orchestrator.
    - Owns the workflow.
    - Validates LLM output.
    - Performs state transitions.
    - Emits avatar + observability events.
    """

    def __init__(self, session: Session, avatar: AvatarProvider):
        self.session = session
        self.state: SessionState = session.state
        self.machine: StateMachine = session.machine
        self.avatar = avatar
        self.planner = PlannerAgent()
        self.interviewer = InterviewerAgent()
        self.evaluator = EvaluatorAgent()
        self.logger = session.logger
        ensure_skills(self.state.skills, DEFAULT_SKILLS)

    # ---------- Turn lifecycle ----------

    def begin_turn(self) -> str:
        tid = new_turn_id()
        self.state.active_turn_id = tid
        return tid

    def is_turn_current(self, turn_id: str) -> bool:
        return self.state.active_turn_id == turn_id

    def cancel_turn(self, turn_id: str):
        if self.is_turn_current(turn_id):
            self.state.active_turn_id = None

    # ---------- Main entry: user text ----------

    async def handle_user_text(self, text: str, turn_id: str) -> None:
        if not self.is_turn_current(turn_id):
            return  # stale

        started = time.time()
        self.session.touch()
        self.logger.log(
            EventType.USER_INPUT_RECEIVED,
            turn_id=turn_id,
            text_length=len(text),
        )

        # Language switch intent detection
        await self._detect_language_switch(text)

        # Route based on state
        st = self.state.state

        if st in (AgentState.IDLE, AgentState.DISCOVERY):
            await self._handle_discovery(text, turn_id)
        elif st == AgentState.READY:
            await self._start_interview(turn_id)
        elif st in (
            AgentState.INTERVIEWING,
            AgentState.PRACTICING,
            AgentState.RETESTING,
        ):
            await self._handle_answer(text, turn_id)
        elif st == AgentState.SUMMARY:
            await self._say("Session complete. Say 'restart' to begin a new session.", turn_id)
        else:
            await self._say("Let's continue.", turn_id)

        latency = (time.time() - started) * 1000
        self.state.total_turn_latency_ms.append(latency)

    # ---------- Discovery ----------

    async def _handle_discovery(self, text: str, turn_id: str):
        # Simple deterministic discovery — collect role, time, context
        answers = self.state.discovery_answers
        lower = text.lower()

        # Extract time hints
        if "minute" in lower or "hour" in lower or " ghanta" in lower or "min" in lower:
            minutes = self._extract_minutes(lower)
            if minutes:
                answers["minutes"] = str(minutes)
                self.state.planned_duration_minutes = minutes

        # Extract role hint
        if any(r in lower for r in ["ai engineer", "ml engineer", "backend", "frontend",
                                     "data", "ai ", "ml ", "engineer", "developer"]):
            answers.setdefault("role", text.strip())

        if "role" not in answers:
            answers["role"] = text.strip()

        # Move state if enough info
        if len(answers) >= 2 or ("minute" in lower or "hour" in lower):
            self.state.user.target_role = answers.get("role", "AI Engineer")
            await self._finish_discovery(turn_id)
        else:
            if self.state.state == AgentState.IDLE:
                self.machine.transition(AgentState.DISCOVERY)
            await self._say(
                "Got it. How much time do you have before the interview, "
                "and what role is it for?",
                turn_id,
            )

    async def _finish_discovery(self, turn_id: str):
        self.state.discovery_complete = True
        if self.state.state == AgentState.IDLE:
            self.machine.transition(AgentState.DISCOVERY)
        self.machine.transition(AgentState.PLANNING)
        self.logger.log(EventType.INTENT_DETECTED, turn_id=turn_id, intent="discovery_complete")

        # Build plan
        plan = self.planner.create_plan(self.state, self.state.planned_duration_minutes)
        self.state.plan = plan
        self.logger.log(
            EventType.PLAN_UPDATED,
            turn_id=turn_id,
            total_minutes=plan.total_minutes,
            items=[i.model_dump() for i in plan.items],
        )

        self.machine.transition(AgentState.READY)

        plan_text = self._plan_to_spoken(plan)
        await self._say(plan_text, turn_id)
        await self._say("Ready for a mock interview?", turn_id)

    def _plan_to_spoken(self, plan: PreparationPlan) -> str:
        parts = [f"Here's your {plan.total_minutes}-minute plan."]
        for item in plan.items[:4]:
            parts.append(f"{item.minutes} minutes on {item.topic}.")
        if plan.focus_note:
            parts.append(plan.focus_note)
        return " ".join(parts)

    def _extract_minutes(self, lower: str) -> Optional[int]:
        import re
        # "3 hours" / "3 ghante" / "20 minutes"
        m = re.search(r"(\d+)\s*(hour|ghant|h\b)", lower)
        if m:
            return min(int(m.group(1)) * 60, 180)
        m = re.search(r"(\d+)\s*(min|minute)", lower)
        if m:
            return min(int(m.group(1)), 180)
        if "1 hour" in lower or "ek ghanta" in lower:
            return 60
        return None

    # ---------- Start interview ----------

    async def _start_interview(self, turn_id: str):
        self.machine.transition(AgentState.INTERVIEWING)
        await self._ask_next_question(turn_id)

    async def _ask_next_question(self, turn_id: str):
        # Time awareness check
        remaining = self.machine.remaining_minutes()
        if remaining <= 0.5:
            await self._end_interview(turn_id)
            return

        if remaining <= 5:
            # Time to wrap up: prioritize weakest topic only
            pass

        question = self.interviewer.next_question(self.state)
        self.state.current_question = question
        self.state.asked_topics.append(question.topic)

        self.logger.log(
            EventType.QUESTION_SELECTED,
            turn_id=turn_id,
            question_id=question.id,
            topic=question.topic,
            difficulty=question.difficulty,
        )

        await self._say(question.text, turn_id)

    async def _handle_answer(self, text: str, turn_id: str):
        if not self.state.current_question:
            await self._ask_next_question(turn_id)
            return

        self.state.current_question.answer = text
        self.machine.transition(AgentState.EVALUATING)
        await self.avatar.set_state(AvatarState.EVALUATING)

        ctx = build_context(self.state, focus=self.state.current_question.topic)
        ctx["remaining_minutes"] = self.machine.remaining_minutes()

        t0 = time.time()
        evaluation = await self.evaluator.evaluate(
            question=self.state.current_question.text,
            answer=text,
            topic=self.state.current_question.topic,
            state_summary=ctx,
        )
        self.state.llm_calls += 1

        self.state.current_question.evaluation = evaluation
        self.state.question_history.append(self.state.current_question)

        self.logger.log(
            EventType.ANSWER_EVALUATED,
            turn_id=turn_id,
            latency_ms=(time.time() - t0) * 1000,
            overall_score=evaluation.overall_score,
            next_action=evaluation.next_action,
        )

        # Skill update
        topic = self.state.current_question.topic
        delta = update_skill_from_evaluation(self.state.skills, topic, evaluation)
        self.logger.log(
            EventType.SKILL_UPDATED,
            turn_id=turn_id,
            skill=topic,
            delta=round(delta, 4),
            new_score=round(self.state.skills[topic].score, 3),
        )

        # Classification
        classification = classify_topic(evaluation)
        if classification == "weak" and topic not in self.state.weak_topics:
            self.state.weak_topics.append(topic)
        elif classification == "strong" and topic not in self.state.strong_topics:
            self.state.strong_topics.append(topic)

        # Avatar emotion
        emotion = map_evaluation_to_avatar(evaluation)
        await self.avatar.set_expression(emotion)

        # Decide next action deterministically
        action = evaluation.next_action
        if action == "TEACH" or classification == "weak":
            await self._teach(turn_id, evaluation)
        elif action == "PRACTICE":
            await self._practice(turn_id, evaluation)
        else:
            await self._brief_feedback_and_continue(turn_id, evaluation)

    async def _brief_feedback_and_continue(self, turn_id: str, evaluation: Evaluation):
        parts = []
        if evaluation.strengths:
            parts.append(f"Good: {evaluation.strengths[0]}.")
        if evaluation.missing_points:
            parts.append(f"Could improve: {evaluation.missing_points[0]}.")
        if parts:
            await self._say(" ".join(parts), turn_id)

        self.machine.transition(AgentState.INTERVIEWING)
        await self.avatar.set_state(AvatarState.SPEAKING)

        # Time-aware check
        if self.machine.remaining_minutes() <= 1:
            await self._end_interview(turn_id)
            return
        await self._ask_next_question(turn_id)

    async def _teach(self, turn_id: str, evaluation: Evaluation):
        topic = evaluation.weakness_topic or (
            self.state.current_question.topic if self.state.current_question else "this topic"
        )
        self.state.teaching_context = topic
        self.machine.transition(AgentState.TEACHING)
        await self.avatar.set_state(AvatarState.TEACHING)

        missing = evaluation.missing_points[0] if evaluation.missing_points else "the core concept"
        teach_text = (
            f"Let's work on {topic}. You missed {missing}. "
            f"Here's the key idea in one line, then we'll practice it."
        )
        await self._say(teach_text, turn_id)
        await self._say(self._teaching_content(topic), turn_id)

        # Move to practice
        await self._practice(turn_id, evaluation, topic_override=topic)

    def _teaching_content(self, topic: str) -> str:
        content = {
            "RAG": (
                "RAG retrieves relevant chunks, then augments the prompt, "
                "then generates. Retrieval quality matters more than model size."
            ),
            "Agents": (
                "An agent plans, calls tools, observes results, and loops until done. "
                "Guardrails prevent runaway loops."
            ),
            "System Design": (
                "Start with requirements, then scale up: load balancer, stateless services, "
                "caching, and async work."
            ),
            "LLMs": (
                "Prompting shapes behavior. Fine-tuning changes weights. "
                "Start with prompting; only fine-tune for specific needs."
            ),
        }
        return content.get(topic, f"Focus on the core definition and one concrete example of {topic}.")

    async def _practice(self, turn_id: str, evaluation: Evaluation, topic_override: Optional[str] = None):
        topic = topic_override or evaluation.weakness_topic or (
            self.state.current_question.topic if self.state.current_question else "Project Explanation"
        )
        self.machine.transition(AgentState.PRACTICING)
        await self.avatar.set_state(AvatarState.LISTENING)

        pq = self.interviewer.practice_question_for(self.state, topic)
        self.state.practice_question = pq
        self.state.current_question = pq
        self.state.retest_pending = True

        await self._say(f"Practice question: {pq.text}", turn_id)

    async def _end_interview(self, turn_id: str):
        self.machine.transition(AgentState.SUMMARY)
        summary = build_summary(self.state)
        self.state.summary = summary.model_dump()
        self.logger.log(
            EventType.SESSION_COMPLETED,
            turn_id=turn_id,
            readiness=summary.readiness_level,
            questions=summary.questions_answered,
        )

        await self.avatar.set_expression(AvatarEmotion.CELEBRATORY
                                          if summary.readiness_level == "ready"
                                          else AvatarEmotion.ENCOURAGING)
        await self.avatar.set_state(AvatarState.CELEBRATING)
        await self._say(summary.spoken_summary, turn_id)

    async def _detect_language_switch(self, text: str):
        lower = text.lower().strip()
        if lower in ("english", "in english", "explain in english") or \
           "english mein" in lower or "in english" in lower:
            self.state.current_language = "english"
        elif lower in ("hindi", "in hindi") or "hindi mein" in lower:
            self.state.current_language = "hindi"
        elif "hinglish" in lower:
            self.state.current_language = "hinglish"

    # ---------- Speaking ----------

    async def _say(self, text: str, turn_id: str):
        if not self.is_turn_current(turn_id):
            return
        await self.avatar.set_state(AvatarState.SPEAKING)
        await self.avatar.speak(text, emotion=AvatarEmotion.NEUTRAL, turn_id=turn_id)
        self.logger.log(EventType.AVATAR_SPEAKING, turn_id=turn_id, text=text)
