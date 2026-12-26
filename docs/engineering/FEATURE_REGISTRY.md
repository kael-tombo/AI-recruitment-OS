# AIROS Feature Registry

> Product names, statuses and menu entries live in `/feature-registry.yaml`.
> The website reads that file. This document holds the evidence behind each
> status. Change both together, then run `npm run registry` in `frontend`.

Canonical status for product and platform capabilities. The frontend copy lives
in `frontend/src/lib/availability.ts`; keep both in sync in the same change.

Statuses: `implemented` (code exists, not verified end to end), `verified`
(acceptance criteria checked with recorded evidence), `pilot` (limited manual
use), `planned`, `blocked` (named blocker), `deprecated`.

Only `verified` and `pilot` may be advertised as available.

| ID | Capability | Status | Evidence / blocker |
| --- | --- | --- | --- |
| IDENTITY-001 | Email/password auth, JWT, MFA, API keys | implemented | Sign-up creates a candidate in a private tenant (`test_registration_boundary.py`); TOTP sign-in codes exercised in the browser (`workspace.spec.ts`); API keys open no route and are not offered. The web app renews an expired session |
| IDENTITY-004 | Workspace members: add, change role, remove and restore access | implemented | `users` table, `tests/test_members.py`, `workspace.spec.ts`. The admin passes on a first password; no email is sent. A removed person is refused at their next request (`test_suspended_workspace.py`). A role change can take 30 minutes to reach an open session |
| IDENTITY-002 | OAuth SSO service | implemented | `apps/sso_service`, mock mode in tests; live providers unconfigured |
| IDENTITY-003 | Legacy `/auth/sso/{provider}` token endpoint | deprecated | Returned unvalidated placeholder tokens; now 501 |
| HIRE-001 | Employer requisitions, candidates, applications | implemented | Dashboard routes; not verified |
| HIRE-002 | Structured interviews and notes | implemented | Not verified |
| INTERVIEW-002 | Interview transcript that the candidate agreed to, and evidence that quotes it | implemented | `apps/interview_transcript_service`, migration 0012, ADR 0018, `tests/test_interview_transcripts.py`, `interview-transcripts.spec.ts`. A person adds the text: no recording, no speech to text, no AI summary. Not tested with people |
| INTERVIEW-001 | Interview guide for a job: drafted by AI or by hand, approved by a named person | implemented | `apps/interview_guide_service`, migration 0008, `tests/test_interview_guides.py`, `guides-and-sharing.spec.ts`. The AI draft ran against a stand-in only, never a real model. Production refuses it (ADR 0013) |
| HIRE-003 | Evidence for each criterion and a decision a person records | implemented | `apps/review_service`, migration 0006, `tests/test_review.py`. An offer, hire or rejection is refused (409) without a decision and a reason. The record cannot be edited; deleting the candidate, application or job erases it. The status shown for a candidate follows the decision and cannot be set to offer, hired or rejected by hand |
| HIRE-005 | A candidate reads a recorded decision, answers once and gets a named reply | implemented | `apps/decision_letter_service`, migration 0010, `tests/test_decision_letters.py`, `decision-letters.spec.ts`. The employer opens it by hand; AIROS sends no message. Not tested with people |
| JOBS-001 | Public job board | implemented | `/jobs`; anonymous visitors get 401 from the job API, so the list is not public yet |
| HIRE-004 | Online application from the public job page | planned | No public endpoint. The form is not routed; the page says applications are not open |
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
| AI-004 | Standard name of a skill from ESCO or the O*NET database, with the rule | implemented | `shared/skills/standard_names.py`, migration 0011, ADR 0017, `tests/test_skill_names.py`, `guides-and-sharing.spec.ts`. Whole names only. Shown to the person; not shared, not used for matching. ISCO not done |
| CAREER-001 | Private candidate workspace | planned | Only the resume page exists (RESUME-003) |
| CAREER-002 | A person shares confirmed claims with an employer, sees who opened them, and stops | implemented | `apps/share_service`, migration 0008, `tests/test_shares.py`, `guides-and-sharing.spec.ts`. Claims are not verified by a third party. Not tested with people |
| PASSPORT-001 | Portable credentials (W3C VC) | planned | — |
| LEARN-001 | Learning pathways | planned | — |
| WORKFORCE-001 | Task-level workforce planning | planned | — |
| MARKET-001 | Aggregate labour-market signals | planned | — |
| BILLING-001 | Subscriptions and invoices | implemented | Mock Stripe mode; no live provider configured. Refunds and credits are operator only; the older routes are withheld (501) |
| SEARCH-001 | Search across the workspace's candidates, jobs and interviews (API) | implemented | `search_service`, `test_search.py`; reads the newest 2,000 records of each kind; history in memory. The app's search box uses the list endpoints |
| OPS-004 | Background job queue | implemented | `test_job_queue.py` with a fake broker; 503 when the broker is down; no run against a real worker |
| OPS-001 | Health and Prometheus metrics | implemented | `/health`, `/metrics` mounted; `/health` takes about 5 s without Redis |
| OPS-003 | Live dashboard updates over WebSocket | implemented | Uses the API address; signs in with its first message (SEC-23). No part of the app publishes an event yet, so only an operator broadcast arrives |
| OPS-005 | Shared editing rooms | blocked | Withheld (501): joining handed out another person's token (SEC-29), and the room socket could never open |
| AI-008 | Candidate chat and interview coach (API only) | implemented | 503 when no model answers, no prepared text; not run with a real model. Scheduling by chat is withheld (501) |
| AI-009 | AI screening of candidates | blocked | Withheld (501): the model got a name and contact details, and a failed call was stored as "no match" |
| TENANT-001 | Workspace record: name, plan, status, usage, limits | implemented | `tenants` table, migration 0007, `test_tenant_management.py`. Plan and status are operator only. A workspace that is not active is refused at the API boundary, at sign-in and on sockets, open ones within 30 s (`test_suspended_workspace.py`). The operator does it, and sets the plan, on `/dashboard/admin/workspaces` (`workspaces.spec.ts`). Every way to add a member, a candidate or a job checks the plan limit (`test_plan_limits.py`). Settings and branding withheld (501) |
| SUPPORT-001 | Support tickets (API only) | implemented | Tables, migration 0007, `test_support.py`. No screen, and nobody is notified |
| CALENDAR-001 | Google and Outlook calendars, interviewer availability | planned | Withheld (501): the meetings were invented |
| OPS-002 | Backup/restore evidence | implemented | Docs and scripts; no restore test run |
| WEB-001 | Truthful public landing page | verified (copy) | Rewritten; visual review pending |
| WEB-002 | Dev-only routes excluded from production | verified | `lib/dev-only.tsx`; `/dev`, `/dashboard/dev/*`, `/graphql/playground` answer 404 in a production build |
| WEB-004 | Dashboard screens outside `feature-registry.yaml` are closed | verified | `isOpenScreen` in `lib/registry.ts`, `workspace.spec.ts`. Assessments and coding sessions are switched off until a runner exists |
| WEB-003 | A withheld capability is shown as unavailable, never as zero | implemented | `Unavailable` component, `isWithheld`, analytics page; other screens pending |
| SEC-007 | Default-deny API boundary; identity headers come from the token | verified | `tests/test_default_deny.py` (public list reviewed, other routes 401) |
| SEC-008 | Withhold invented results instead of returning them | implemented | `shared/core/withheld.py`, more than 50 routes, ADR 0006 |
| AI-005 | CENTRAL-BRAIN gateway client (register, submit, poll, cancel, health) | verified | Contract checked against platform `3b2cdce`; `scripts/live_resume_check.py` |
| AI-006 | Signed, deduplicated platform webhooks | implemented | `apps/brain_service`, `tests/test_resume_slice.py`; no real delivery yet |
| PRIVACY-002 | Export everything kept about a candidate | implemented | `shared/gdpr/candidate_export.py`, tested against every table that erasure reads. JSON only; API only, admin only. The resume file is downloaded apart |
| PRIVACY-003 | A person downloads their data and erases their own account | implemented | `/dashboard/settings`, `tests/test_own_account.py`. `workspace.spec.ts`. Candidate accounts only, with the password. Not tested with people |
| PRIVACY-001 | Erase a candidate or an account, with proof | implemented | `shared/gdpr`, `tests/test_candidate_erasure.py` searches the whole database after erasing. Copies outside the database remain (`PRIVACY_REVIEW.md`). For a candidate record: API only, admin only |
| AI-007 | No personal data to the platform until cross-system deletion exists | implemented | `CB_PERSONAL_DATA_APPROVED`, ADR 0013 |
| RESUME-001 | Resume upload, deterministic text extraction, duplicate detection | implemented | `apps/resume_service`; PDF and DOCX; scans refused with a reason |
| RESUME-002 | Professional claim extraction with quote evidence | implemented | Real run `run_aa0e6647006d482e814053346cb54f45` on one synthetic resume; accuracy not measured; production refuses personal data |
| RESUME-003 | Candidate review of claims, cancel, delete | implemented | `/dashboard/my-resume`, browser run with a real model; English only; not tested with people |
| RESUME-004 | One real model run through CENTRAL-BRAIN | verified | `run_aa0e6647006d482e814053346cb54f45`, 2026-12-15 |
