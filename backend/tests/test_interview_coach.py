"""Tests for the Interview Coach feature."""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, patch

from shared.interview_coach.engine import CoachUnavailable, InterviewCoach


@pytest.fixture
def coach() -> InterviewCoach:
    return InterviewCoach()


class TestEngineAsync:
    @pytest.mark.asyncio
    async def test_generate_practice_questions_llm_success(self, coach: InterviewCoach) -> None:
        mock_resp = AsyncMock()
        mock_resp.content = '[{"question":"Q1","looking_for":"L1","sample_answer":"A1","red_flags":["R1"]}]'
        with patch.object(coach.llm, "complete", return_value=mock_resp):
            result = await coach.generate_practice_questions(
                job_title="Engineer",
                job_description="Build stuff",
                interview_type="technical",
                count=1,
            )
        assert len(result) == 1
        assert result[0]["question"] == "Q1"

    @pytest.mark.asyncio
    async def test_evaluate_answer_llm_success(self, coach: InterviewCoach) -> None:
        mock_resp = AsyncMock()
        mock_resp.content = '{"score":8,"strengths":["Good"],"weaknesses":["Brief"],"improvements":["More detail"],"overall_feedback":"Nice"}'
        with patch.object(coach.llm, "complete", return_value=mock_resp):
            result = await coach.evaluate_answer(
                question="Tell me about yourself",
                candidate_answer="I am a developer.",
                job_context="Senior role",
            )
        assert result["score"] == 8
        assert "strengths" in result

    @pytest.mark.asyncio
    async def test_generate_interview_prep_llm_success(self, coach: InterviewCoach) -> None:
        mock_resp = AsyncMock()
        mock_resp.content = '{"key_topics":["T1"],"common_questions":["Q1"],"company_research_points":["C1"],"questions_to_ask":["A1"],"tips":["Tip1"]}'
        with patch.object(coach.llm, "complete", return_value=mock_resp):
            result = await coach.generate_interview_prep(
                job_title="PM",
                company_info="AI startup",
                interview_type="behavioral",
            )
        assert "key_topics" in result
        assert result["key_topics"] == ["T1"]


    @pytest.mark.parametrize("reply", [RuntimeError("boom"), "not json", '"text"'])
    async def test_no_prepared_text_replaces_a_missing_answer(self, coach: InterviewCoach, reply) -> None:
        mock = {"side_effect": reply} if isinstance(reply, Exception) else {"return_value": AsyncMock(content=reply)}
        with patch.object(coach.llm, "complete", **mock):
            for call in (
                coach.generate_practice_questions("Engineer", "Build"),
                coach.evaluate_answer("Q", "A", "ctx"),
                coach.generate_interview_prep("PM", "AI", "behavioral"),
            ):
                with pytest.raises(CoachUnavailable):
                    await call


class TestEndpoints:
    @pytest.mark.parametrize(("path", "body"), [
        ("practice-questions", {}), ("evaluate-answer", {"question": "Q", "answer": "A"}), ("prep-guide", {}),
    ])
    async def test_no_model_answers_503(self, path: str, body: dict) -> None:
        from httpx import ASGITransport, AsyncClient
        from main import app
        from shared.ai.llm_router import LLMRouter
        from shared.core.security import create_access_token

        token = create_access_token({"sub": "test", "role": "recruiter", "tenant_id": "test-tenant"})
        with patch.object(LLMRouter, "complete", side_effect=RuntimeError("boom")):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                response = await client.post(
                    f"/api/v1/interview-coach/{path}", json=body, headers={"Authorization": f"Bearer {token}"}
                )
        assert response.status_code == 503

    @pytest.mark.asyncio
    async def test_practice_questions_endpoint(self) -> None:
        from httpx import ASGITransport, AsyncClient
        from main import app
        from shared.core.security import create_access_token
        from shared.ai.llm_router import LLMRouter

        token = create_access_token({"sub": "test", "email": "t@t.com", "role": "recruiter", "tenant_id": "test-tenant"})
        headers = {"Authorization": f"Bearer {token}"}

        mock_resp = AsyncMock()
        mock_resp.content = '[{"question":"Q1","looking_for":"L1","sample_answer":"A1","red_flags":["R1"]}]'

        with patch.object(LLMRouter, "complete", return_value=mock_resp):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test", headers=headers) as client:
                response = await client.post(
                    "/api/v1/interview-coach/practice-questions",
                    json={"job_title": "Engineer", "interview_type": "technical", "count": 1},
                )
        assert response.status_code == 200
        data = response.json()
        assert "questions" in data
        assert data["job_title"] == "Engineer"

    @pytest.mark.asyncio
    async def test_evaluate_answer_endpoint(self) -> None:
        from httpx import ASGITransport, AsyncClient
        from main import app
        from shared.core.security import create_access_token
        from shared.ai.llm_router import LLMRouter

        token = create_access_token({"sub": "test", "email": "t@t.com", "role": "recruiter", "tenant_id": "test-tenant"})
        headers = {"Authorization": f"Bearer {token}"}

        mock_resp = AsyncMock()
        mock_resp.content = '{"score":7,"strengths":["Clear"],"weaknesses":["Brief"],"improvements":["Detail"],"overall_feedback":"OK"}'

        with patch.object(LLMRouter, "complete", return_value=mock_resp):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test", headers=headers) as client:
                response = await client.post(
                    "/api/v1/interview-coach/evaluate-answer",
                    json={"question": "Q?", "answer": "A.", "job_context": "ctx"},
                )
        assert response.status_code == 200
        data = response.json()
        assert "score" in data

    @pytest.mark.asyncio
    async def test_prep_guide_endpoint(self) -> None:
        from httpx import ASGITransport, AsyncClient
        from main import app
        from shared.core.security import create_access_token
        from shared.ai.llm_router import LLMRouter

        token = create_access_token({"sub": "test", "email": "t@t.com", "role": "recruiter", "tenant_id": "test-tenant"})
        headers = {"Authorization": f"Bearer {token}"}

        mock_resp = AsyncMock()
        mock_resp.content = '{"key_topics":["T"],"common_questions":["Q"],"company_research_points":["C"],"questions_to_ask":["A"],"tips":["Tip"]}'

        with patch.object(LLMRouter, "complete", return_value=mock_resp):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test", headers=headers) as client:
                response = await client.post(
                    "/api/v1/interview-coach/prep-guide",
                    json={"job_title": "PM", "interview_type": "behavioral"},
                )
        assert response.status_code == 200
        data = response.json()
        assert "prep_guide" in data

    @pytest.mark.asyncio
    async def test_evaluate_answer_missing_fields(self) -> None:
        from httpx import ASGITransport, AsyncClient
        from main import app
        from shared.core.security import create_access_token

        token = create_access_token({"sub": "test", "email": "t@t.com", "role": "recruiter", "tenant_id": "test-tenant"})
        headers = {"Authorization": f"Bearer {token}"}

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test", headers=headers) as client:
            response = await client.post(
                "/api/v1/interview-coach/evaluate-answer",
                json={"question": ""},
            )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_unauthorized_returns_401(self) -> None:
        from httpx import ASGITransport, AsyncClient
        from main import app

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/interview-coach/practice-questions",
                json={"job_title": "Engineer"},
            )
        assert response.status_code in (401, 403)
