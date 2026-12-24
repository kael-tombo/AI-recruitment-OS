"""AI-powered interview coaching engine."""
from __future__ import annotations

import json
import logging
from typing import Any

from shared.ai.llm_router import LLMRouter

logger = logging.getLogger("interview_coach.engine")


class CoachUnavailable(RuntimeError):
    """No model gave a usable answer."""


class InterviewCoach:
    """Provides AI-powered interview preparation and evaluation."""

    def __init__(self) -> None:
        self.llm = LLMRouter()

    async def generate_practice_questions(
        self,
        job_title: str,
        job_description: str,
        interview_type: str = "technical",
        count: int = 5,
    ) -> list[dict[str, Any]]:
        prompt = (
            f"Generate {count} {interview_type} interview questions for a {job_title} position.\n\n"
            f"Job Description:\n{job_description}\n\n"
            "For each question, provide:\n"
            "1. The question text\n"
            "2. What the interviewer is looking for\n"
            "3. A sample good answer\n"
            "4. Red flags to avoid\n\n"
            "Return as JSON array:\n"
            '[{"question":"...","looking_for":"...","sample_answer":"...","red_flags":["...","..."]}]'
        )
        return await self._ask(prompt, 0.7, list)

    async def evaluate_answer(
        self,
        question: str,
        candidate_answer: str,
        job_context: str,
    ) -> dict[str, Any]:
        prompt = (
            f"Evaluate this interview answer.\n\n"
            f"Question: {question}\n\n"
            f"Candidate's Answer: {candidate_answer}\n\n"
            f"Job Context: {job_context}\n\n"
            'Provide feedback in JSON format:\n'
            '{"score":1-10,"strengths":["..."],"weaknesses":["..."],"improvements":["..."],"overall_feedback":"..."}'
        )
        return await self._ask(prompt, 0.3, dict)

    async def generate_interview_prep(
        self,
        job_title: str,
        company_info: str,
        interview_type: str,
    ) -> dict[str, Any]:
        prompt = (
            f"Create an interview preparation guide for a {job_title} position.\n\n"
            f"Company Info: {company_info}\n"
            f"Interview Type: {interview_type}\n\n"
            "Provide in JSON format:\n"
            '{"key_topics":["..."],"common_questions":["..."],"company_research_points":["..."],"questions_to_ask":["..."],"tips":["..."]}'
        )
        return await self._ask(prompt, 0.5, dict)

    async def _ask(self, prompt: str, temperature: float, shape: type) -> Any:
        """The model's JSON, or :class:`CoachUnavailable`. Never a prepared text."""
        try:
            resp = await self.llm.complete([{"role": "user", "content": prompt}], temperature=temperature)
            result = json.loads(resp.content)
        except Exception as exc:
            logger.warning("interview_coach.no_model_answer err=%s", type(exc).__name__)
            raise CoachUnavailable from exc
        if not isinstance(result, shape):
            raise CoachUnavailable
        return result
