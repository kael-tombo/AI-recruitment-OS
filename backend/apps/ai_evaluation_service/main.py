"""AI Evaluation Service — Multi-dimensional candidate evaluation with weighted scoring."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from shared.core.withheld import withheld

_WITHHELD_CAPABILITY = "candidate_evaluation"
_WITHHELD_REASON = (
    "Scores were computed from the characters of the candidate id. Withheld: AIROS does not score people without job-related evidence and human review."
)


# ── In-Memory Store ─────────────────────────────────────────────────────────────

_evaluations: dict[str, dict[str, Any]] = {}
_feedback: dict[str, list[dict[str, Any]]] = {}


# ── Request Models ──────────────────────────────────────────────────────────────

class EvaluationCriteria(BaseModel):
    skill_weight: float = Field(default=0.35, ge=0.0, le=1.0, description="Weight for skills score")
    experience_weight: float = Field(default=0.30, ge=0.0, le=1.0, description="Weight for experience score")
    culture_fit_weight: float = Field(default=0.20, ge=0.0, le=1.0, description="Weight for culture fit")
    communication_weight: float = Field(default=0.15, ge=0.0, le=1.0, description="Weight for communication")
    required_skills: list[str] = Field(default_factory=list, description="Required skills for the role")
    min_years_experience: int = Field(default=0, ge=0, description="Minimum years of experience")


class EvaluationRequest(BaseModel):
    candidate_id: str = Field(..., description="Candidate identifier")
    job_id: str | None = Field(None, description="Target job identifier")
    evaluation_type: str = Field(default="comprehensive", description="Type of evaluation")
    criteria: EvaluationCriteria | None = Field(None, description="Custom evaluation criteria with weights")


class CompareRequest(BaseModel):
    candidate_ids: list[str] = Field(..., min_length=2, description="Candidate IDs to compare")
    job_id: str | None = Field(None, description="Target job identifier")


class FeedbackRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5, description="Feedback rating 1-5")
    comment: str | None = Field(None, description="Optional comment")
    was_helpful: bool = Field(default=True, description="Whether the evaluation was useful")
    reviewer: str | None = Field(None, description="Reviewer identifier")


# ── Response Models ─────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str = "healthy"
    service: str = "ai-evaluation"


# ── Router ──────────────────────────────────────────────────────────────────────

router = APIRouter()


def _candidate_seed_scores(candidate_id: str) -> dict[str, float]:
    """Deterministic scores per candidate for consistency across calls."""
    seed = sum(ord(c) for c in candidate_id) % 100
    base = 6.5 + (seed % 25) / 10.0  # 6.5-8.9 range
    return {
        "skill_score": min(10.0, base + 0.5),
        "experience_score": min(10.0, base + 0.2),
        "culture_fit_score": min(10.0, base - 0.3),
        "communication_score": min(10.0, base),
        "problem_solving_score": min(10.0, base + 0.4),
    }


def _compute_weighted_score(scores: dict[str, float], criteria: EvaluationCriteria) -> float:
    """Compute weighted average using criteria weights."""
    total_weight = (
        criteria.skill_weight + criteria.experience_weight
        + criteria.culture_fit_weight + criteria.communication_weight
    )
    if total_weight == 0:
        total_weight = 1.0
    weighted = (
        scores["skill_score"] * criteria.skill_weight
        + scores["experience_score"] * criteria.experience_weight
        + scores["culture_fit_score"] * criteria.culture_fit_weight
        + scores["communication_score"] * criteria.communication_weight
    ) / total_weight
    return round(weighted, 2)


def _build_skill_scores(candidate_id: str, required_skills: list[str]) -> dict[str, float]:
    """Build per-skill scores."""
    skills = required_skills or ["Python", "PostgreSQL", "Kubernetes", "System Design"]
    seed = sum(ord(c) for c in candidate_id)
    result = {}
    for i, skill in enumerate(skills):
        result[skill] = round(min(10.0, 6.5 + ((seed + i * 13) % 35) / 10.0), 1)
    return result


def _recommendation(overall: float) -> str:
    if overall >= 8.5:
        return "strong_hire"
    if overall >= 7.0:
        return "hire"
    if overall >= 5.5:
        return "no_decision"
    return "no_hire"


@router.get("/health", response_model=HealthResponse, tags=["AI Evaluation"])
async def health():
    return HealthResponse()


@router.post("/evaluate", tags=["AI Evaluation"], summary="Evaluate candidate with weighted scoring")
async def evaluate_candidate(data: EvaluationRequest):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.get("/list", tags=["AI Evaluation"], summary="List all evaluations")
async def list_evaluations():
    items = list(_evaluations.values())
    return {"data": items, "total": len(items)}


@router.get("/{evaluation_id}/explain", tags=["AI Evaluation"], summary="Explain evaluation score")
async def explain_evaluation(evaluation_id: str):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.post("/{evaluation_id}/feedback", tags=["AI Evaluation"], summary="Submit feedback on an evaluation")
async def submit_feedback(evaluation_id: str, data: FeedbackRequest):
    if evaluation_id not in _evaluations:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    feedback_id = f"fb_{uuid.uuid4().hex[:10]}"
    entry = {
        "id": feedback_id,
        "evaluation_id": evaluation_id,
        "rating": data.rating,
        "comment": data.comment,
        "was_helpful": data.was_helpful,
        "reviewer": data.reviewer,
        "submitted_at": datetime.now(timezone.utc).isoformat(),
    }
    _feedback.setdefault(evaluation_id, []).append(entry)
    return {"id": feedback_id, "evaluation_id": evaluation_id, "recorded": True}


@router.get("/{evaluation_id}/feedback", tags=["AI Evaluation"], summary="Get feedback on an evaluation")
async def get_feedback(evaluation_id: str):
    if evaluation_id not in _evaluations:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    entries = _feedback.get(evaluation_id, [])
    avg_rating = round(sum(e["rating"] for e in entries) / len(entries), 2) if entries else None
    return {
        "evaluation_id": evaluation_id,
        "feedback": entries,
        "total": len(entries),
        "average_rating": avg_rating,
    }


@router.post("/compare", tags=["AI Evaluation"], summary="Compare candidates side-by-side")
async def compare_candidates(data: CompareRequest):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.get("/benchmarks", tags=["AI Evaluation"], summary="Get evaluation benchmarks")
async def get_benchmarks():
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)
