# AIROS Feature Registry

Canonical status for product and platform capabilities. The frontend copy lives
in `frontend/src/lib/availability.ts`; keep both in sync in the same change.

Statuses: `implemented` (code exists, not verified end to end), `verified`
(acceptance criteria checked with recorded evidence), `pilot` (limited manual
use), `planned`, `blocked` (named blocker), `deprecated`.

Only `verified` and `pilot` may be advertised as available.

| ID | Capability | Status | Evidence / blocker |
| --- | --- | --- | --- |
| IDENTITY-001 | Email/password auth, JWT, MFA, API keys | implemented | Routes under `/api/v1/auth`; not exercised E2E in this audit |
| IDENTITY-002 | OAuth SSO service | implemented | `apps/sso_service`, mock mode in tests; live providers unconfigured |
| IDENTITY-003 | Legacy `/auth/sso/{provider}` token endpoint | deprecated | Returned unvalidated placeholder tokens; now 501 |
| HIRE-001 | Employer requisitions, candidates, applications | implemented | Dashboard routes; not verified |
| HIRE-002 | Structured interviews and notes | implemented | Not verified |
| HIRE-003 | Human decision record and appeal | planned | Not found in code |
| JOBS-001 | Public job board with apply flow | implemented | `/jobs`, `/jobs/[id]/apply` |
| JOBS-002 | Source provenance, freshness, salary/sponsorship transparency | planned | Source fields not confirmed in schema |
| ASSESS-001 | Tenant- and owner-scoped session access | verified | `backend/tests/test_fail_closed_guards.py` (cross-tenant 404) |
| ASSESS-002 | Durable assessment sessions | verified | `assessment_sessions` table, migration 0004, `test_ppe_session_survives_a_restart` |
| ASSESS-005 | Versioned rubrics and hidden tests | blocked | No rubric versioning in the schema |
| WF-001 | Execute an automation workflow step | blocked | No step executor; trigger returns 501 and writes no run (ADR 0006) |
| ASSESS-003 | Isolated code execution | blocked | No container/microVM runner; execution gate defaults off |
| ASSESS-004 | Reviewer calibration and sign-off | planned | Not found |
| AI-001 | No mock completions in production | verified | `resolve_allow_mock`, tests; production always refuses |
| AI-002 | Model gateway with retries, budget, versioning | implemented | `LLMRouter`; retries/budgets incomplete |
| AI-003 | Evidence extraction with page/span citations | implemented | Parsers exist; accuracy not evaluated |
| AI-004 | Skill normalization to ESCO/O*NET/ISCO | planned | Alias tables not confirmed |
| CAREER-001 | Private candidate workspace | planned | Dashboard is employer-oriented |
| CAREER-002 | Candidate-approved sharing to employers | planned | No `ShareGrant` model found |
| PASSPORT-001 | Portable credentials (W3C VC) | planned | — |
| LEARN-001 | Learning pathways | planned | — |
| WORKFORCE-001 | Task-level workforce planning | planned | — |
| MARKET-001 | Aggregate labour-market signals | planned | — |
| BILLING-001 | Subscriptions and invoices | implemented | Mock Stripe mode; no live provider configured |
| OPS-001 | Health and Prometheus metrics | implemented | `/health`, `/metrics` mounted |
| OPS-002 | Backup/restore evidence | implemented | Docs and scripts; no restore test run |
| WEB-001 | Truthful public landing page | verified (copy) | Rewritten; visual review pending |
| WEB-002 | Dev-only routes excluded from production | blocked | `dashboard/dev/*`, `/graphql/playground` still routable |
| WEB-003 | A withheld capability is shown as unavailable, never as zero | implemented | `Unavailable` component, `isWithheld`, analytics page; other screens pending |
| SEC-007 | Default-deny API boundary; identity headers come from the token | verified | `tests/test_default_deny.py` (public list reviewed, other routes 401) |
| SEC-008 | Withhold invented results instead of returning them | implemented | `shared/core/withheld.py`, 48 routes, ADR 0006 |
| AI-005 | CENTRAL-BRAIN gateway client (register, submit, poll, cancel, health) | implemented | `shared/brain/`, `tests/test_brain_client.py`; no live project configured |
| AI-006 | Signed, deduplicated platform webhooks | implemented | `apps/brain_service`, `tests/test_resume_slice.py` |
| AI-007 | No personal data to the platform until cross-system deletion exists | implemented | `CB_PERSONAL_DATA_APPROVED`, ADR 0013 |
| RESUME-001 | Resume upload, deterministic text extraction, duplicate detection | implemented | `apps/resume_service`; PDF and DOCX; scans refused with a reason |
| RESUME-002 | Professional claim extraction with quote evidence | implemented | `shared/resume_intelligence/`; tested against an in-process stand-in only |
| RESUME-003 | Candidate review of claims, cancel, delete | implemented | Routes under `/api/v1/resumes`; UI not verified |
| RESUME-004 | One real model run through CENTRAL-BRAIN | blocked | No project, key or signing secret configured; no live check script yet |
