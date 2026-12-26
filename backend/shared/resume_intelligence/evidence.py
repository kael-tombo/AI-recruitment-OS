"""Deterministic checks on what a model returned. Valid JSON is not evidence."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from shared.core.models.resume_intelligence import EvidenceStatus
from shared.resume_intelligence.workflow import MAX_CLAIMS
from shared.skills.taxonomy import SKILL_ALIASES, normalize_skill

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_PHONE = re.compile(r"(?<![\w/])\+?\(?\d[\d ().-]{7,}\d(?!\w)")


def redact_contacts(text: str) -> str:
    """Remove contact details the extraction does not need.

    Names and addresses have no reliable pattern and can remain.
    """
    text = _EMAIL.sub("[email]", text)
    text = _URL.sub("[link]", text)

    def phone(match: re.Match[str]) -> str:
        raw = match.group()
        digits = re.sub(r"\D", "", raw)
        is_years = re.fullmatch(r"(?:19|20)\d{2}\D+(?:19|20)\d{2}", raw.strip())
        return raw if is_years or not 8 <= len(digits) <= 15 else "[phone]"

    return _PHONE.sub(phone, text)


class ExtractedClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["skill", "experience", "education", "credential", "language", "project"]
    label: str = Field(min_length=1, max_length=200)
    organization: str | None = Field(default=None, max_length=200)
    period: str | None = Field(default=None, max_length=200)
    quote: str = Field(min_length=1, max_length=600)


class ExtractorOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claims: list[ExtractedClaim] = Field(max_length=MAX_CLAIMS)


@dataclass(frozen=True)
class CheckedClaim:
    claim: ExtractedClaim
    evidence_status: EvidenceStatus
    normalized_skill: str | None


def fold(text: str) -> str:
    """The same words, whatever the case, the line breaks and the kind of quotation mark."""
    text = unicodedata.normalize("NFKC", text).casefold()
    text = text.translate(str.maketrans({"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"}))
    return re.sub(r"\s+", " ", text).strip()


def _mentions(term: str, passage: str) -> bool:
    """Whole-term match, so "Go" is not found inside "Google"."""
    folded = fold(term)
    return bool(folded) and re.search(rf"(?<!\w){re.escape(folded)}(?!\w)", passage) is not None


def _skill_names(label: str) -> set[str]:
    canonical = SKILL_ALIASES.get(fold(label))
    aliases = {alias for alias, target in SKILL_ALIASES.items() if target == canonical} if canonical else set()
    return {label, *aliases}


def check_claims(output: ExtractorOutput, source_text: str) -> list[CheckedClaim]:
    """Grade each claim against the exact text that was sent to the model."""
    source = fold(source_text)
    checked: list[CheckedClaim] = []
    seen: set[tuple[str, ...]] = set()
    for claim in output.claims:
        key = (claim.kind, fold(claim.label), fold(claim.organization or ""), fold(claim.period or ""))
        if key in seen:
            continue
        seen.add(key)
        quote = fold(claim.quote)
        if not quote or quote not in source:
            status = EvidenceStatus.UNSUPPORTED
        else:
            names = _skill_names(claim.label) if claim.kind == "skill" else {claim.label}
            named = any(_mentions(name, quote) for name in names)
            # The details can sit on a neighbouring line, so look in the whole text.
            details = all(fold(d) in source for d in (claim.organization, claim.period) if d)
            status = EvidenceStatus.QUOTED if named and details else EvidenceStatus.INFERRED
        skill = normalize_skill(claim.label) if claim.kind == "skill" else None
        checked.append(CheckedClaim(claim=claim, evidence_status=status, normalized_skill=skill))
    return checked
