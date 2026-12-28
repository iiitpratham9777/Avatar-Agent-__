from __future__ import annotations
import json
from typing import Optional
import httpx

from app.config import get_settings
from app.models.evaluation import Evaluation
from app.tools.evaluation import validate_evaluation, fallback_evaluation


class EvaluatorAgent:
    """
    Evaluates answers. Uses LLM with strict structured output validation;
    falls back to deterministic evaluator on failure.
    """

    def __init__(self):
        self.settings = get_settings()

    async def evaluate(
        self,
        question: str,
        answer: str,
        topic: str,
        state_summary: dict,
    ) -> Evaluation:
        prompt = self._build_prompt(question, answer, topic, state_summary)

        for attempt in range(self.settings.max_llm_retries + 1):
            try:
                data = await self._call_llm(prompt)
                return validate_evaluation(data)
            except Exception:
                continue

        return fallback_evaluation(answer, topic)

    def _build_prompt(self, question: str, answer: str, topic: str, state_summary: dict) -> str:
        return f"""You are an interview evaluator. Evaluate the candidate's answer.

Topic: {topic}
Question: {question}
Answer: {answer}

Context:
- Role: {state_summary.get('target_role')}
- Language: {state_summary.get('current_language')}
- Skills: {json.dumps(state_summary.get('skills', {}))}

Return ONLY valid JSON matching this exact schema (no markdown, no explanation):
{{
  "overall_score": <0-10>,
  "technical_correctness": <0-10>,
  "relevance": <0-10>,
  "completeness": <0-10>,
  "clarity": <0-10>,
  "reasoning": <0-10>,
  "communication": <0-10>,
  "strengths": [<string>],
  "missing_points": [<string>],
  "technical_issues": [<string>],
  "next_action": "CONTINUE" | "TEACH" | "PRACTICE" | "RETEST",
  "weakness_topic": "<string>"
}}

Rules:
- next_action = "TEACH" if overall_score < 5 or major missing concepts.
- next_action = "PRACTICE" if score is 5-6.5.
- next_action = "CONTINUE" if score >= 6.5 and no critical gaps.
- weakness_topic must be one of the skill names.
- Be honest and specific. Do not inflate scores.
"""

    async def _call_llm(self, prompt: str) -> dict:
        s = self.settings
        if not s.llm_api_key:
            raise RuntimeError("LLM API key not configured")

        async with httpx.AsyncClient(timeout=s.llm_timeout_seconds) as client:
            resp = await client.post(
                f"{s.llm_base_url}/chat/completions",
                headers={"Authorization": f"Bearer {s.llm_api_key}"},
                json={
                    "model": s.llm_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                    "response_format": {"type": "json_object"},
                },
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            return json.loads(content)
