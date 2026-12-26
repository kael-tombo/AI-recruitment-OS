"""Every kind of AI work. A kind that is missing here gets no webhook and no catch-up."""
from shared.brain.tasks import TaskKind
from shared.interview_guides.service import KIND as INTERVIEW_GUIDE
from shared.resume_intelligence.service import KIND as RESUME_EXTRACTION

KINDS: tuple[TaskKind, ...] = (RESUME_EXTRACTION, INTERVIEW_GUIDE)
