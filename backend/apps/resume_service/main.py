"""Resume Service: a person's own documents, and AI claims they review.

Only the uploader can read a document. Nothing here is visible to a recruiter
until a sharing flow with explicit consent exists.
"""
from __future__ import annotations

import asyncio
import hashlib
from datetime import datetime, timezone
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import defer

from apps.brain_service.main import optional_brain_client, require_brain_client
from shared.auth.dependencies import require_authenticated_user
from shared.brain import BrainClient, BrainError
from shared.core.database import get_db_dependency
from shared.core.models.resume_intelligence import (
    ResumeClaim,
    ResumeDocument,
    ResumeExtraction,
    ReviewStatus,
    TextStatus,
)
from shared.middleware.rate_limit import rate_limit_ai
from shared.resume_intelligence import service
from shared.resume_intelligence.documents import MAX_FILE_BYTES, DocumentRejected, read_document
from shared.skills.standard_names import find_standard_name

router = APIRouter()
MAX_DOCUMENTS_PER_PERSON = 20

Db = Annotated[AsyncSession, Depends(get_db_dependency)]
User = Annotated[dict, Depends(require_authenticated_user)]


class HealthResponse(BaseModel):
    status: str = "healthy"
    service: str = "resume"


class DocumentView(BaseModel):
    id: str
    file_name: str
    content_type: str
    size_bytes: int
    text_status: str
    created_at: datetime


class ExtractionView(BaseModel):
    id: str
    document_id: str
    status: str
    error: str | None
    input_tokens: int | None
    output_tokens: int | None
    cost_usd: float | None
    waiting_until: datetime | None
    created_at: datetime
    finished_at: datetime | None


class ClaimView(BaseModel):
    id: str
    kind: str
    label: str
    organization: str | None
    period: str | None
    normalized_skill: str | None
    skill_match: dict[str, Any] | None
    quote: str
    evidence_status: str
    review_status: str
    corrected_label: str | None
    reviewed_at: datetime | None


class DocumentDetail(DocumentView):
    extraction: ExtractionView | None = None
    claims: list[ClaimView] = []


class DocumentList(BaseModel):
    data: list[DocumentView]
    total: int


class ExtractionRequest(BaseModel):
    # Sending a resume to an AI provider needs a deliberate yes each time.
    consent_to_ai_processing: Literal[True]


class ClaimReview(BaseModel):
    decision: Literal["accepted", "corrected", "rejected"]
    corrected_label: str | None = Field(default=None, min_length=1, max_length=200)

    @model_validator(mode="after")
    def _correction_has_text(self) -> ClaimReview:
        if (self.decision == "corrected") != bool(self.corrected_label and self.corrected_label.strip()):
            raise ValueError("corrected_label is required for a correction, and only for a correction")
        return self


class DeletionResult(BaseModel):
    deleted: bool = True
    remaining_copies: int
    message: str


def _view(model: type[BaseModel], row: object) -> BaseModel:
    return model.model_validate(row, from_attributes=True)


async def _own_document(db: AsyncSession, document_id: str, user: dict, *, with_text: bool = False) -> ResumeDocument:
    stmt = select(ResumeDocument).where(
        ResumeDocument.id == document_id,
        ResumeDocument.tenant_id == user["tenant_id"],
        ResumeDocument.owner_user_id == user["id"],
    )
    stmt = stmt.options(defer(ResumeDocument.content))
    if not with_text:
        stmt = stmt.options(defer(ResumeDocument.text))
    document = (await db.execute(stmt)).scalar_one_or_none()
    if document is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    return document


async def _own_extraction(db: AsyncSession, document_id: str, extraction_id: str, user: dict) -> ResumeExtraction:
    await _own_document(db, document_id, user)
    extraction = await db.get(ResumeExtraction, extraction_id)
    if extraction is None or extraction.document_id != document_id:
        raise HTTPException(status_code=404, detail="Extraction not found")
    return extraction


def _tenant(user: dict) -> str:
    if not user["tenant_id"]:
        raise HTTPException(status_code=403, detail="This account does not belong to a workspace")
    return user["tenant_id"]


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse()


@router.post("/upload", response_model=DocumentView, status_code=201, summary="Upload a resume")
async def upload(db: Db, user: User, response: Response, file: UploadFile = File(...)) -> BaseModel:
    """The same file uploaded twice by the same person returns the first document."""
    tenant_id = _tenant(user)
    content = await file.read(MAX_FILE_BYTES + 1)
    name = (file.filename or "resume").replace("\\", "/").rsplit("/", 1)[-1][:255]
    try:
        parsed = await asyncio.to_thread(read_document, content, name)
    except DocumentRejected as exc:
        raise HTTPException(status_code=exc.status, detail={"code": exc.code, "message": exc.message}) from exc

    digest = hashlib.sha256(content).hexdigest()
    mine = (ResumeDocument.tenant_id == tenant_id, ResumeDocument.owner_user_id == user["id"])
    same_file = select(ResumeDocument).where(*mine, ResumeDocument.sha256 == digest)
    existing = (await db.execute(same_file)).scalar_one_or_none()
    if existing:
        response.status_code = 200
        return _view(DocumentView, existing)
    if (await db.execute(select(func.count()).select_from(ResumeDocument).where(*mine))).scalar_one() >= MAX_DOCUMENTS_PER_PERSON:
        raise HTTPException(status_code=409, detail="Delete an older resume before you upload another one.")
    document = ResumeDocument(
        tenant_id=tenant_id,
        owner_user_id=user["id"],
        file_name=name,
        content_type=parsed.content_type,
        size_bytes=len(content),
        sha256=digest,
        content=content,
        text=parsed.text,
        text_status=(TextStatus.EXTRACTED if parsed.has_text else TextStatus.NO_TEXT).value,
    )
    db.add(document)
    try:
        await db.commit()
    except IntegrityError:  # the same file arrived twice at the same moment
        await db.rollback()
        document = (await db.execute(same_file)).scalar_one()
        response.status_code = 200
    return _view(DocumentView, document)


@router.get("/", response_model=DocumentList, summary="My resumes")
async def list_documents(db: Db, user: User) -> DocumentList:
    stmt = (
        select(ResumeDocument)
        .where(ResumeDocument.tenant_id == user["tenant_id"], ResumeDocument.owner_user_id == user["id"])
        .options(defer(ResumeDocument.content), defer(ResumeDocument.text))
        .order_by(ResumeDocument.created_at.desc())
    )
    rows = [_view(DocumentView, row) for row in (await db.execute(stmt)).scalars()]
    return DocumentList(data=rows, total=len(rows))


@router.get("/{document_id}", response_model=DocumentDetail, summary="A resume, its latest extraction and claims")
async def get_document(document_id: str, db: Db, user: User) -> DocumentDetail:
    document = await _own_document(db, document_id, user)
    latest = await db.execute(
        select(ResumeExtraction)
        .where(ResumeExtraction.document_id == document_id)
        .order_by(ResumeExtraction.created_at.desc())
        .limit(1)
    )
    extraction = latest.scalar_one_or_none()
    claims: list[BaseModel] = []
    if extraction:
        stmt = select(ResumeClaim).where(ResumeClaim.extraction_id == extraction.id).order_by(ResumeClaim.position)
        claims = [_view(ClaimView, row) for row in (await db.execute(stmt)).scalars()]
    return DocumentDetail(
        **_view(DocumentView, document).model_dump(),
        extraction=_view(ExtractionView, extraction) if extraction else None,
        claims=claims,
    )


@router.delete("/{document_id}", response_model=DeletionResult, summary="Delete a resume and everything derived from it")
async def delete_document(
    document_id: str, db: Db, user: User, client: BrainClient | None = Depends(optional_brain_client)
) -> DeletionResult:
    document = await _own_document(db, document_id, user)
    remaining = await service.delete_document(db, client, document)
    message = "The resume and its claims were deleted."
    if remaining:
        message += (
            " The text that was sent for AI processing, without contact details, is still held by the AI platform."
            " Its erasure has been recorded as pending."
        )
    return DeletionResult(remaining_copies=remaining, message=message)


@router.post(
    "/{document_id}/extractions",
    response_model=ExtractionView,
    status_code=202,
    summary="Extract claims with AI",
    dependencies=[Depends(rate_limit_ai())],
)
async def start_extraction(
    document_id: str,
    _consent: ExtractionRequest,
    db: Db,
    user: User,
    client: BrainClient = Depends(require_brain_client),
) -> BaseModel:
    document = await _own_document(db, document_id, user, with_text=True)
    try:
        extraction, created = await service.request_extraction(db, document, user["id"])
    except service.ExtractionNotAllowed as exc:
        raise HTTPException(status_code=422, detail={"code": "no_text", "message": str(exc)}) from exc
    if created:
        extraction = await service.advance(db, client, extraction.id) or extraction
    return _view(ExtractionView, extraction)


@router.get("/{document_id}/extractions/{extraction_id}", response_model=ExtractionView, summary="Extraction progress")
async def get_extraction(
    document_id: str,
    extraction_id: str,
    db: Db,
    user: User,
    client: BrainClient | None = Depends(optional_brain_client),
) -> BaseModel:
    extraction = await _own_extraction(db, document_id, extraction_id, user)
    if client is not None and service.due_for_check(extraction):
        extraction = await service.advance(db, client, extraction_id) or extraction
    return _view(ExtractionView, extraction)


@router.post("/{document_id}/extractions/{extraction_id}/cancel", response_model=ExtractionView, summary="Cancel an extraction")
async def cancel_extraction(
    document_id: str,
    extraction_id: str,
    db: Db,
    user: User,
    client: BrainClient | None = Depends(optional_brain_client),
) -> BaseModel:
    extraction = await _own_extraction(db, document_id, extraction_id, user)
    try:
        extraction = await service.cancel(db, client, extraction_id) or extraction
    except BrainError as exc:
        raise HTTPException(status_code=503, detail={"code": "ai_unavailable", "message": str(exc)}) from exc
    return _view(ExtractionView, extraction)


@router.patch("/{document_id}/claims/{claim_id}", response_model=ClaimView, summary="Accept, correct or reject a claim")
async def review_claim(document_id: str, claim_id: str, review: ClaimReview, db: Db, user: User) -> BaseModel:
    await _own_document(db, document_id, user)
    claim = await db.get(ResumeClaim, claim_id)
    if claim is None or claim.document_id != document_id:
        raise HTTPException(status_code=404, detail="Claim not found")
    claim.review_status = ReviewStatus(review.decision).value
    claim.corrected_label = review.corrected_label.strip() if review.corrected_label else None
    if claim.kind == "skill":
        claim.skill_match = await asyncio.to_thread(find_standard_name, claim.corrected_label or claim.label)
    claim.reviewed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    await db.commit()
    return _view(ClaimView, claim)
