"""Resume Analysis Service — AI-powered resume parsing and analysis."""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from shared.core.withheld import withheld

_WITHHELD_CAPABILITY = "resume_analysis"
_WITHHELD_REASON = (
    "Every resume received the same invented analysis. Use POST /api/v1/resumes/{id}/extractions, which quotes the document."
)


# ── In-Memory Store ─────────────────────────────────────────────────────────────

_analyses: dict[str, dict[str, Any]] = {}


# ── Request Models ──────────────────────────────────────────────────────────────

class AnalyzeRequest(BaseModel):
    candidate_id: str = Field(..., description="Candidate identifier")
    resume_text: str = Field(default="", description="Resume text content")
    job_id: str | None = Field(None, description="Target job ID for matching")


class ExtractRequest(BaseModel):
    text: str = Field(..., description="Text to extract skills from")


class CompareRequest(BaseModel):
    candidate_id_1: str = Field(..., description="First candidate ID")
    candidate_id_2: str = Field(..., description="Second candidate ID")


# ── Response Models ─────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str = "healthy"
    service: str = "resume-analysis"


class ResumeAnalysisResult(BaseModel):
    candidate_id: str
    skills: list[dict[str, Any]]
    experience_years: int
    education: list[dict[str, Any]]
    summary: str
    seniority_level: str
    confidence_score: float


# ── Router ──────────────────────────────────────────────────────────────────────

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["Resume Analysis"])
async def health():
    return HealthResponse()


@router.post("/analyze", tags=["Resume Analysis"], summary="AI-powered resume analysis")
async def analyze_resume(data: AnalyzeRequest):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.post("/extract", tags=["Resume Analysis"], summary="Extract skills from text")
async def extract_skills(data: ExtractRequest):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.post("/compare", tags=["Resume Analysis"], summary="Compare two resumes")
async def compare_resumes(data: CompareRequest):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)
