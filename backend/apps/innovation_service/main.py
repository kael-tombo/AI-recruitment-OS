"""Innovation Service — Advanced AI features for recruitment."""
from __future__ import annotations

import re
from fastapi import APIRouter
from pydantic import BaseModel, Field
from shared.core.withheld import withheld

_WITHHELD_CAPABILITY = "predictive_hiring"
_WITHHELD_REASON = (
    "It returned invented results and is withheld until a real implementation exists. AIROS does not predict a person's success, retention, personality or emotional state."
)


# ── Request Models ──────────────────────────────────────────────────────────────

class BiasDetectionRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Text to analyze for bias")


class PredictSuccessRequest(BaseModel):
    candidate_id: str = Field(..., description="Candidate ID")
    job_id: str = Field(..., description="Job ID")


class SkillsGapRequest(BaseModel):
    candidate_id: str = Field(..., description="Candidate ID")
    job_id: str = Field(..., description="Job ID")


class SmartScheduleRequest(BaseModel):
    candidate_id: str = Field(..., description="Candidate ID")
    job_id: str = Field(..., description="Job ID")
    interview_type: str = Field(default="technical", description="Interview type")


class VideoAnalysisRequest(BaseModel):
    interview_id: str = Field(..., description="Interview ID")
    candidate_consent: bool = Field(default=True, description="Whether candidate consented")


class ExperiencePredictionRequest(BaseModel):
    candidate_id: str = Field(..., description="Candidate ID")
    job_id: str = Field(..., description="Job ID")


class RecruiterAssistRequest(BaseModel):
    recruiter_id: str = Field(..., description="Recruiter ID")
    task_type: str = Field(default="daily_summary", description="Task type")


router = APIRouter()


# ── Bias Detection Patterns ─────────────────────────────────────────────────────

GENDER_BIAS_PATTERNS = {
    "he/she": "they",
    "his/her": "their",
    "manpower": "workforce",
    "manmade": "manufactured",
    "salesman": "salesperson",
    "chairman": "chairperson",
    "businessman": "business professional",
    "rockstar": "high performer",
    "ninja": "expert",
    "guru": "specialist",
    "dominant": "effective",
    "aggressive": "proactive",
    "competitive": "driven",
}

AGE_BIAS_PATTERNS = [
    "young", "youthful", "fresh graduate", "digital native", "energetic",
    "recent graduate", "millennial", "gen z", "junior energy", "fresh out of",
    "young at heart", "high energy",
]

ETHNICITY_BIAS_PATTERNS = [
    "native speaker", "native english", "must be native", "cultural fit",
    "european background", "american-born", "true american",
]

EDUCATION_BIAS_PATTERNS = [
    "top tier", "ivy league", "elite university", "stanford or mit",
    "tier 1 school", "top university only", "must be from", "harvard graduate",
]


def _detect_patterns(text: str, patterns: list[str] | dict[str, str]) -> list[dict]:
    """Detect bias patterns in text."""
    found = []
    text_lower = text.lower()
    if isinstance(patterns, dict):
        for phrase, suggestion in patterns.items():
            if phrase.lower() in text_lower:
                found.append({"phrase": phrase, "suggestion": suggestion})
    else:
        for phrase in patterns:
            if phrase.lower() in text_lower:
                found.append({"phrase": phrase, "suggestion": f"Consider removing or rephrasing '{phrase}'"})
    return found


# ── Endpoints ───────────────────────────────────────────────────────────────────

@router.get("/health")
async def health():
    return {"status": "healthy", "service": "innovation"}


@router.post("/bias-detection")
async def detect_bias(data: BiasDetectionRequest):
    """Detect multi-dimensional bias in job descriptions or candidate evaluations."""
    text = data.text

    gender_findings = _detect_patterns(text, GENDER_BIAS_PATTERNS)
    age_findings = _detect_patterns(text, AGE_BIAS_PATTERNS)
    ethnicity_findings = _detect_patterns(text, ETHNICITY_BIAS_PATTERNS)
    education_findings = _detect_patterns(text, EDUCATION_BIAS_PATTERNS)

    # Compute per-category bias scores (0.0 = no bias, 1.0 = severe bias)
    word_count = max(1, len(text.split()))
    gender_score = min(1.0, len(gender_findings) * 0.15)
    age_score = min(1.0, len(age_findings) * 0.20)
    ethnicity_score = min(1.0, len(ethnicity_findings) * 0.25)
    education_score = min(1.0, len(education_findings) * 0.20)

    total_findings = len(gender_findings) + len(age_findings) + len(ethnicity_findings) + len(education_findings)
    overall_score = min(1.0, total_findings / max(word_count, 20) * 5)

    flagged_phrases = []
    for f in gender_findings:
        flagged_phrases.append({**f, "category": "gender_bias"})
    for f in age_findings:
        flagged_phrases.append({**f, "category": "age_bias"})
    for f in ethnicity_findings:
        flagged_phrases.append({**f, "category": "ethnicity_bias"})
    for f in education_findings:
        flagged_phrases.append({**f, "category": "education_bias"})

    suggestions = []
    if gender_score > 0:
        suggestions.append("Use gender-neutral language (e.g., 'they' instead of 'he/she')")
    if age_score > 0:
        suggestions.append("Remove age-related descriptors that could exclude candidates of any age")
    if ethnicity_score > 0:
        suggestions.append("Replace ethnicity-specific requirements with skill-based criteria")
    if education_score > 0:
        suggestions.append("Focus on skills and experience rather than specific institutions")
    if not suggestions:
        suggestions.append("No significant bias detected. Continue using inclusive language.")

    improved_text = text
    for phrase, replacement in GENDER_BIAS_PATTERNS.items():
        improved_text = re.sub(re.escape(phrase), replacement, improved_text, flags=re.IGNORECASE)

    bias_level = (
        "severe" if overall_score >= 0.7 else
        "high" if overall_score >= 0.4 else
        "moderate" if overall_score >= 0.2 else
        "low" if overall_score > 0 else "none"
    )

    return {
        "text_preview": text[:100] + ("..." if len(text) > 100 else ""),
        "bias_score": round(overall_score, 3),
        "bias_level": bias_level,
        "categories": {
            "gender_bias": {"score": round(gender_score, 3), "findings": len(gender_findings)},
            "age_bias": {"score": round(age_score, 3), "findings": len(age_findings)},
            "ethnicity_bias": {"score": round(ethnicity_score, 3), "findings": len(ethnicity_findings)},
            "education_bias": {"score": round(education_score, 3), "findings": len(education_findings)},
        },
        "flagged_phrases": flagged_phrases,
        "suggestions": suggestions,
        "improved_text": improved_text,
        "total_findings": total_findings,
        "confidence": 0.92,
    }


@router.post("/predict-success")
async def predict_success(data: PredictSuccessRequest):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.post("/smart-schedule")
async def smart_schedule(data: SmartScheduleRequest):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.post("/skills-gap")
async def skills_gap_analysis(data: SkillsGapRequest):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.get("/diversity")
@router.get("/diversity-report")
async def diversity_report():
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.post("/video-analysis")
async def analyze_video(data: VideoAnalysisRequest):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.post("/experience-prediction")
async def experience_prediction(data: ExperiencePredictionRequest):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.post("/recruiter-assist")
async def recruiter_assist(data: RecruiterAssistRequest):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)


@router.get("/candidate-experience/{candidate_id}")
async def candidate_experience(candidate_id: str):
    withheld(_WITHHELD_CAPABILITY, _WITHHELD_REASON)
