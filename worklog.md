# Worklog

## Batch 1 — 2026-12-13 — Phase 0 baseline and fail-closed slice

- Branch: `airos/phase0-baseline-failclosed`
- Base HEAD: `c480117` (master)
- Stories: AI-001, SEC-001, ASSESS-001, SEC-002, SEC-005, SEC-006, WEB-001 (copy)

### Decisions

- `01_MASTER_BLUEPRINT.md` was absent. The task prompt was treated as scope.
- Mock AI, host code execution and demo seeding are development-only and default
  off. Production refuses them regardless of configuration.
- PPE sessions are bound to tenant + owner; cross-tenant access returns 404
  without echoing the id.
- The PPE heuristic "score" was removed. No result is produced until a real
  runner exists.
- Public landing page copy and metadata were replaced with provable statements
  and a single availability registry.

### Changed files

- `backend/shared/core/config.py` — `LLM_ALLOW_MOCK`, `CODE_EXECUTION_ENABLED`,
  `DEMO_ENABLED=false`, `is_production`.
- `backend/shared/ai/llm_router.py` — fail-closed mock resolution, explicit
  `LLMUnavailable`.
- `backend/shared/coding/sandbox.py` — disabled by default, production refusal,
  `sys.executable` for Python.
- `backend/shared/assessments/access.py` — new pure access-check helper.
- `backend/apps/ppe_service/main.py` — tenant/owner binding, 404/403 mapping,
  503 execution-unavailable, no heuristic scoring.
- `backend/apps/coding_assessment/main.py` — reports execution availability.
- `backend/apps/auth_service/main.py` — legacy SSO endpoint 501; seed-demo
  requires admin, off in production.
- `backend/main.py` — demo seeding gated.
- `backend/tests/test_fail_closed_guards.py` — new: 15 tests.
- `backend/tests/test_coding_assessment.py` — opt-in execution; asserts no score.
- `frontend/src/app/(public)/page.tsx` — rewritten, truthful.
- `frontend/src/app/(public)/layout.tsx` — nav, bridge mark, real footer links.
- `frontend/src/app/layout.tsx` — metadata and JSON-LD corrected.
- `frontend/src/lib/availability.ts` — new availability registry.
- `frontend/tailwind.config.ts` — AIROS brand tokens.
- `docs/engineering/*`, `docs/adr/*`, `docs/brand/BRAND_GUIDE.md`, `AGENTS.md`.

### Commands and results

```
cd backend
.venv/Scripts/python -m pytest tests/test_fail_closed_guards.py -q -p no:cacheprovider
→ 15 passed (exit 0)

cd frontend
npm ci --no-audit --no-fund
→ 803 packages added (exit 0)
```

Full backend suite: **not run**. Repository pins Python 3.12 dependencies; this
machine has Python 3.14 and the pinned set does not install. Tracked as B-001.

### Known failures / limitations

- PPE sessions remain in memory (not durable, not multi-worker).
- No isolated assessment runner exists; Assess is `blocked`.
- Landing page rendered copy not yet viewed in a browser (build check pending).
- Many duplicate hyphenated service packages and two migration trees remain.
- Public `/pricing` and `/about` pages were not audited for false claims.

### Next action

1. Run `npm run build` and view the landing page at 360px and 1280px.
2. B-001: create a Python 3.12 environment and record the full-suite baseline.
3. ASSESS-002: move PPE sessions to a tenant-scoped table with migration and
   rollback.

## Batch 2 — 2026-12-14 — Default-deny boundary and withheld capabilities

- Stories: SEC-007, SEC-008 (AI-003 partial)
- ADRs: 0005, 0006

### What changed

- `backend/shared/middleware/default_deny.py` — new ASGI boundary. A route is
  private unless it is on a short reviewed public list. `X-Tenant-ID` and
  `X-User-ID` from the caller are replaced with the token values. Operator-only
  stores need the operator role.
- `backend/shared/core/withheld.py` — new `withheld()` helper. It answers `501`
  with code `capability_withheld`.
- 48 endpoints in `ai_orchestrator`, `ai_evaluation_service`, `analytics_service`,
  `calendar_service`, `candidate_service`, `compliance_service`,
  `compliance_automation_service`, `dashboard_service`, `export_service`,
  `innovation_service`, `resume_analysis_service`, `talent_intelligence_service`
  and others now withhold instead of returning invented results. That explains
  most of the deleted lines in this branch.
- Migration `backend/alembic/versions/0001_baseline.py` starts one migration
  tree under `backend/alembic`; the root `alembic/` tree was removed.

### Tests

`backend/tests/test_default_deny.py` — new. It fails if an unreviewed route
answers without a token, and checks that a caller cannot set its own tenant.

## Batch 3 — 2026-12-14 — CENTRAL-BRAIN gateway and the resume slice

- Stories: AI-005, AI-006, AI-007, RESUME-001..003
- ADRs: 0004, 0007, 0013

### What changed

- `backend/shared/brain/` — typed client for the platform product API:
  registration of an agent and a workflow, run submission with an
  `Idempotency-Key`, polling, cancel, health, HMAC webhook signatures. Retries
  only cover calls that are safe to repeat. The client never logs keys.
- `backend/apps/brain_service/` — `/api/v1/brain/status` and
  `/api/v1/brain/webhook`. The webhook checks the signature over the raw body
  and the timestamp, then deduplicates by event id. It is a hint, not proof.
- `backend/shared/resume_intelligence/` — document validation and text
  extraction (PDF, DOCX, zip-bomb and scan refusal), redaction of contacts,
  claim evidence checking, the versioned workflow definition, the service and a
  reconciler for lost events and restarts.
- `backend/shared/core/models/resume_intelligence.py` — documents, extractions,
  claims, webhook receipts, erasure obligations. Migration
  `0003_resume_intelligence.py`.
- `backend/apps/resume_service/main.py` — upload, list, read, extract, poll,
  cancel, delete. Every route is tenant- and owner-scoped.
- Per ADR 0013, production refuses personal-data runs until the platform can
  delete them (`CB_PERSONAL_DATA_APPROVED=false` by default).

### Commands and results (run 2026-12-14)

```
cd backend
.venv/Scripts/python -m pytest tests/test_fail_closed_guards.py \
  tests/test_coding_assessment.py tests/test_default_deny.py \
  tests/test_brain_client.py tests/test_resume_evidence.py \
  tests/test_resume_slice.py -q -p no:cacheprovider
→ 116 passed

cd frontend
npx next build
→ exit 0, 73/73 static pages
```

The ad-hoc venv needed `prometheus_client`, `redis`, `cryptography`, `pyotp`,
`qrcode`, `python-multipart`, `jinja2`, `PyMuPDF`, `python-docx` and
`fastapi==0.115.6` (the pinned version). With a newer FastAPI (0.168) the route
inspection in `test_resume_slice.py` fails, because included routers are no
longer flat. No product code was changed for that; the environment was pinned.

### Frontend build fixes (2026-12-14)

- `(public)/layout.tsx` now wraps its content in `ToastProvider`. `/jobs` and
  `/jobs/saved` use toasts and failed prerendering without it.
- `dashboard/search/page.tsx` is now a server page that renders the client UI in
  a `Suspense` boundary (`search-client.tsx`). `useSearchParams()` needs one.

### Known limitations

- The resume slice was tested only against an in-process stand-in for
  CENTRAL-BRAIN. No real agent run has been made: no project, key or signing
  secret exists here. Tracked as RESUME-004.
- The landing page was not viewed in a browser at any screen size.
- PPE sessions are still in memory; Assess stays blocked.

### Next action

1. RESUME-004: configure a development CENTRAL-BRAIN project, add a small live
   smoke script, and record the real run ids in the worklog.
2. View the landing page at 360px and 1280px and fix what is wrong.
3. ASSESS-002: durable tenant-scoped assessment sessions.

## Batch 4 — 2026-12-14 — Durable assessment sessions and honest workflow runs

- Stories: ASSESS-002, WF-001
- Pain points: PP-006, PP-003
- ADR: 0006 (extended)

### What changed

- `backend/shared/core/models/assessment_session.py` — new `assessment_sessions`
  table: tenant, owner, problem, status, hint and submission counters, nullable
  result columns. No result column is filled until a verified runner exists.
- `backend/apps/ppe_service/main.py` — the process-wide `SESSIONS_DB` is gone.
  Every route loads and saves its row. `execute` commits the submission count
  before it answers 503, so a saved submission is not lost.
- `backend/alembic/versions/0004_assessment_sessions.py` — new migration with a
  matching downgrade.
- `backend/apps/workflow_engine/main.py` — `POST /workflows/{id}/trigger` used to
  write a run that marked each step `completed` without running any step. It now
  returns 501 `capability_withheld` and writes no run.
- `backend/tests/test_e2e.py` — assertions follow the real answers: withheld
  endpoints answer 501 with a code, admin-only routes use an admin token,
  workflow fields are `is_active`, and a 200 must carry the real structure.

### Commands and results

```
cd backend
.venv/Scripts/python -m pytest tests/test_e2e.py tests/test_fail_closed_guards.py \
  tests/test_coding_assessment.py tests/test_default_deny.py \
  tests/test_brain_client.py tests/test_resume_evidence.py \
  tests/test_resume_slice.py -q -p no:cacheprovider
→ 128 passed
```

New test `test_ppe_session_survives_a_restart` writes a session to a SQLite file,
disposes the engine, opens the file again and reads the session and its hint
count through HTTP.

### Known failures

`tests/integration/test_api_ppe.py` has 3 failures: it posts to `/ppe/sessions`
with an old body (`interview_id`, `duration`), and that path is not mounted, so
it answers 404. These tests were stale before this batch and were not run by the
command above. They are not evidence for or against this change.

### Next action

1. ASSESS-005: rubric versions and hidden tests, then an isolated runner
   (ASSESS-003) so execution can return a real result.
2. View the landing page at 360px and 1280px.
3. RESUME-004: a real CENTRAL-BRAIN project and one real run.

## Batch 5 — 2026-12-14 — Audit set, missing ADRs and product registry

- Deliverables: A (repository assessment), B (product alignment), C (ADRs)
- Stories: none new; documentation and truth reconciliation

### What changed

- `docs/audit/` — 10 files plus an index: current state, feature inventory,
  architectural debt, security findings, AI integrity, persistence, platform
  capability matrix, frontend/backend alignment, migration matrix, production
  readiness. Every claim names its evidence, and every gap says "not inspected".
- `docs/adr/README.md` — index that maps the mission's ADR-001..012 to the files
  this repository actually has.
- `docs/adr/0008` real AI and failure handling, `0009` knowledge and evidence
  ownership, `0010` cross-system retention, `0011` product availability,
  `0012` incremental modular architecture.
- `docs/product/PAIN_POINT_REGISTRY.md` — the 16 pain points, each marked as an
  unvalidated hypothesis with a plan for what would validate it.
- `backend/shared/brain/contracts.py` — the docstring said the schema mirrors
  the platform source. It does not: the platform repository is not on this
  machine. It now says so and names RESUME-004.

### Findings recorded in this batch

- 62 routers mounted, 79 frontend pages, 15 hyphenated duplicate service
  directories, 25+ services with module-level stores.
- The CENTRAL-BRAIN repository is absent, so no contract row is verified.
- G2 (real platform run) and G6 (assessment integrity) are not met. AIROS no
  longer invents results; it cannot yet prove real ones.

### Commands

No test run in this batch: documentation and one docstring only. The previous
run stands at 128 passed for the backend set and a passing frontend build.

### Next action

RESUME-004 first: it is the only path that can move G2 and G3.

## Batch 6 — 2026-12-14 — Backlog, user stories and an honest unavailable state

- Deliverable: D (execution backlog)
- Story: AIROS-S003
- Pain points: PP-016, PP-003
- ADR: 0011

### What changed

- `docs/engineering/BACKLOG.md` — 15 ordered stories with dependencies and the
  gate each one releases.
- `docs/engineering/USER_STORIES.md` — four stories in the required YAML shape,
  with evidence and honest status.
- `frontend/src/services/api/client.ts` — `APIError` now carries `code` and
  `capability`. The API sends `detail` as an object for withheld routes, and the
  old parser put that object into `message`, so screens showed `[object Object]`.
  New `isWithheld()` helper.
- `frontend/src/components/ui/unavailable.tsx` — says a capability is not
  available, shows its code, links to the availability list. It shows no number.
- `dashboard/analytics/page.tsx` — three calls went through
  `Promise.allSettled` and a rejection became `{}`, which rendered as zeroes.
  A rejection now shows the unavailable state or an error with a working retry.
  Also fixed the CSV export: cells were joined with a newline instead of a comma.

### Commands and results

```
cd frontend && npx next build
→ exit 0, 73/73 static pages
```

No backend change in this batch, so the backend suite was not re-run.

### Known limitations

- Only the analytics screen was converted. About 20 other screens still turn a
  withheld answer into an empty list or a zero.
- The screen was not viewed in a browser. The build proves it compiles, not that
  it reads well.

### Next action

1. Convert the remaining screens that call withheld routes (backlog 8).
2. Backlog 1 and 2: the platform project and the contract check.

## Batch 7 — 2026-12-15 — First real model run, resume review screen, and the holes it exposed

- Deliverables: F (CENTRAL-BRAIN integration), H (first vertical slice)
- Stories: AIROS-S001, AIROS-S005; backlog 1, 2, 3, 5, 11
- Pain points: PP-003, PP-016

### What changed

- Contract checked against the platform source at `3b2cdce`. The run budget was
  removed: the platform accepts it and ignores it.
- `backend/scripts/live_resume_check.py` starts a throwaway platform and drives
  the real app with a synthetic resume that contains an injected instruction.
- `/dashboard/my-resume`: upload, consent, progress, stop, confirm, correct,
  reject, delete. English only.
- Sign-up creates candidates only, each in a private tenant. Before this, the
  request could ask for `super_admin` and receive it.
- A closed dashboard socket no longer stops the API.
- Private API answers are no longer kept by browser or service-worker caches.
- Developer pages answer 404 in production. The application form is closed,
  because no endpoint receives it.
- Tenant usage shows counted rows or nothing. It used to be fixed numbers.
- Tablets had no navigation between 768 and 1023 px. Fixed, with the hydration
  errors that came from the same hook.

### Evidence

| Check | Result |
| --- | --- |
| Live run `run_aa0e6647006d482e814053346cb54f45` | 15.5 s, 9 of 9 expected facts, 10 of 10 claims quoted, injection not followed |
| New boundary tests before the fix | failed: a stranger received `super_admin` with status 200 |
| Registration, socket, default-deny, cache, resume and brain tests after the fix | pass |
| Migrations and `test_resume_slice.py` on Postgres 17 | pass, 26 tests |
| Browser run on a production build, real API, database and model | exit 0, no server traceback, no hydration error, no overflow at 360 px |

### Limits

- One synthetic resume. No accuracy figure, no real person.
- Accounts created earlier keep their old role and the shared tenant `default`.
- No real webhook delivery and no platform outage were exercised.
- The full backend suite has many failures. The comparison with the previous
  commit is recorded in batch 8.

## Batch 8 — 2026-12-16 — Public website, product registry, sign-in pages

- Source: directive V4.0, phases 1 and 2, and the start of phase 3

### What changed

- `feature-registry.yaml` is the single source for products and statuses. The
  build fails if a status, route or translation is wrong, or the copy is stale.
- New public site in English and French: home, 12 product pages, 4 solution
  pages, trust, pricing, about, contact. No product is shown as available.
- The contact form saves to the database through `POST /api/v1/contact`. The
  old form could not work: CSRF refused it and its fields did not match.
- Sign-in and register rewritten. Removed: invented customers, testimonial,
  accuracy and SOC 2 claims, a trial that does not exist, "remember me" and
  links that did nothing, and social sign-in buttons whose return page is
  missing.
- Accounts with two-factor could not sign in: the app took the "code needed"
  answer for a success. There is now a code step, with backup codes.
- `/jobs` redirects to the Jobs product page, because visitors got a 401.
- Removed `i18n` from `next.config.js`. With it, every `[slug]` page answered
  404 in production while working in development.
- Public pages no longer load the five app dictionaries: 332 kB to 111 kB of
  first-load JavaScript on the home page, as reported by `next build`.

### Evidence

| Check | Result |
| --- | --- |
| `npm run build` | exit 0, registry check included |
| All 23 sitemap URLs on the production build | 200; unknown product 404 |
| Browser, real API and Postgres: sign-up, wrong password, wrong code, backup code, crafted return link, contact | pass |
| Ten pages at 360 px | no sideways scrolling |
| `pytest tests/test_contact.py tests/test_default_deny.py` | 17 passed |
| Migration 0005 on Postgres 17 | upgrade, downgrade, upgrade pass |

### Limits

- No Industries or Resources pages: there is nothing true to put there yet.
- No terms of service or privacy policy exist. Both are needed before launch.
- No password reset by email, and no reset or verification page.
- No accessibility audit. No JavaScript unit-test runner.
- Signed-in pages still have the old design, and the help and compliance pages
  still make claims that are not true. They are next.

### Backend suite compared with the commit before batch 7 (`f94dec8`)

No regression found. The suite was already failing on the older commit.

- Full run on this branch, before the last test updates: 418 failed, 2290
  passed, 44 errors. Later fixes are not included in that count.
- The same run on the old commit stopped at 71 % after 40 minutes. The 27 files
  with failures were then run one by one there: 440 failures and errors in 26
  files; `test_realtime.py` hung until its 400 s limit. That is the endless
  socket loop fixed in batch 7, or is consistent with it.
- 11 of those files were rerun on this branch, then the machine ran out of
  memory. Two tests failed only here: they asked for another tenant's usage and
  expected invented numbers. They now expect 404.
- `test_hardening.py` run alone fails the same 20 tests on both commits.
- For the files not rerun, every test that failed in the full run also failed
  on the old commit, except `test_realtime.py`, which cannot be compared: 8
  fail here from an unsupported keyword in the test itself.
- 12 failures in `test_two_factor.py` came from a missing Pillow in the local
  environment. With it installed, the file passes.


## Batch 9 — 2026-12-19 — Landing story, app shell, and a decision a person records

Method: the `site-craft` skill from `kael-tombo/Web-Design-Skills`. Its andrui
server was not available, so its manual checklist was used.

### What changed

- **Review desk** (`/dashboard/reviews/[id]`, `apps/review_service`, migration
  0006). Each job criterion collects evidence, with its source and author. An
  offer, a hire or a rejection needs a person, a reason and a saved copy of the
  evidence. The older stage endpoints now refuse those moves with 409.
- **Jobs**: criteria can be entered and edited; before, no screen allowed it.
- **Pipeline** and **home** rebuilt on real counts. The old pipeline failed with
  an endless request loop; the old home showed withheld figures as zeros.
- **App shell**: the menu comes from `feature-registry.yaml` and the role.
- **Help and compliance**: invented accuracy, SOC 2, GDPR, support-hours and
  integration claims are gone. Help links to the stored contact form, because
  support tickets live in memory and are lost on restart.
- **Landing**: an invented resume, labelled as such, whose sentences are tied to
  a role's needs while scrolling. Still version for reduced motion and no script.
- Brand colours and two self-hosted typefaces now apply to every screen.
- `translator()` in `locale-store.ts` is stable: 73 files created a new function
  on each render, which caused request loops.

### Evidence

| Check | Result |
| --- | --- |
| `npm run build` | exit 0; home 117 kB, review desk 125 kB first-load JavaScript |
| `pytest` review, applications, default deny, fail-closed, contact | 66 passed |
| `npx playwright test` landing, jobs, pipeline, at 1440 and 390 px, production build, real API and Postgres | 10 passed |
| 33 backend files that touch jobs or candidates, against commit `1efdbd0` | 29 files: 194 failures on both, same tests |
| The other 4 hit a 150 s limit on both. Job and candidate tests of 3 of them | 45 failed, 6 passed on both, same tests |
| Migration 0006 on Postgres 17 | upgrade, downgrade, upgrade pass |
| `scripts/contrast_check.py` | all pairs AA or better |

### Limits

- `test_job_queue.py` was not compared: it hangs on both commits. The full
  backend suite was not run.
- A candidate's separate `status` field can still be changed without a decision.
- A candidate cannot see a decision or appeal it.
- The general API limit is 60 requests a minute per person. Fast clicking
  through older screens can reach it.
- Browser specs for other screens still click a "demo credentials" button that
  batch 8 removed, so they cannot pass. CI also starts no API for them.
- Candidates, Interviews, Offers and Settings have the new colours and shell but
  their old layout. Screens outside the registry left the menu; their URLs work.
- Removed as unused: the old applicant board, onboarding checklist, quick-action
  button, dashboard customizer and widgets, and the old landing example.

## Batch 10 — 2026-12-19 — Candidate status follows decisions; browser tests that run

### What changed

- **Status gap closed.** "Offer", "hired" and "rejected" next to a candidate's
  name now come only from a recorded decision. The edit, bulk and GraphQL
  endpoints refuse them with `decision_required`. The status follows the
  applications after a decision, a new application or an erasure. An old status
  that no application supports can still be corrected by hand.
- Bulk delete now also erases a candidate's applications, evidence and decisions.
- **Candidate page**: the Applications tab listed every job as if the person had
  applied. It now lists real applications. "Add to job" creates one; before, it
  reported success without doing so.
- **Sign-out** never ended the session: the server refused the request and the
  browser kept its token. Fixed on both sides.
- Interviews and Offers show names, which the API did not send.
- AI Copilot: an empty conversation reloaded without end and lost messages.
- Tabs scroll sideways on a phone instead of widening the page.
- **Browser tests** rewritten. Each signs in to its own synthetic workspace
  (`backend/scripts/seed_browser_tests.py`). The 13 old spec and helper files
  that needed the removed demo button are gone. Pixel comparisons had no stored
  images; `layout.spec.ts` checks widths, dark mode and page errors instead. CI
  now starts a database and the API for them.

### Evidence

| Check | Result |
| --- | --- |
| `npx playwright test`, production build, real API and Postgres | 53 passed |
| `pytest` review, applications, default deny, fail-closed, contact | 76 passed |
| 14 related API test files against commit `1efdbd0` | 8 failed, 125 errors on both, same tests |
| `npm run build`, `npx tsc --noEmit` | exit 0 |

### Limits

- The CI job was not run. `ci.yml` now also runs for `master`.
- Merging two candidates does not move the applications of the one removed.
- "Shortlist" on the candidate page reports success, but the API ignores it.
- After sign-out an access token stays valid on the server for up to 30 minutes.
- Removed as unused: `components/pipeline/` (three files, the old board).

## Batch 11 — 2026-12-19 — Merging two records keeps the hiring record

`POST /candidates/merge` deleted the duplicate and left its applications,
evidence, decisions, interviews, offers and consents pointing at nobody.
`shared/core/merge.py` now moves them to the person who is kept.

- Both applied to the same job: one application stays (the decided one, or the
  one that went further) and takes the evidence and interviews of the other.
- Both hold a decision for the same job: refused with 409 `both_decided`, and
  nothing changes. A person says which one stands.

| Check | Result |
| --- | --- |
| `pytest tests/test_review.py` | 29 passed |
| `pytest` duplicate detection, applications, default deny, fail-closed | 85 passed |
| Merge with evidence and a decision on Postgres 17 | moved, status followed |

Limits: no screen offers a merge yet. The duplicate's profile, skills, work
history, talent pools, email sequences and AI screening results are not moved.
Records orphaned by earlier merges are not repaired.

## Batch 12 — 2026-12-19 — The shortlist is saved

"Shortlist" sent its change in a field the API ignored and reported success. It
is now stored in the candidate's existing tags (no migration), shown with a star
in the candidate list, and the list can be filtered by it. A merge keeps it. The
candidate page loads its four lists at the same time instead of one by one.

| Check | Result |
| --- | --- |
| `pytest` review, duplicate detection, bulk operations | 86 passed |
| `npm run build` | exit 0 |
| `npx playwright test`, production build, real API and Postgres | 55 passed |

The first browser run had 2 failures: the candidate page was still loading after
10 s, just after the server started. They passed after the loading change; the
exact cause of that delay was not measured.

Limits: the shortlist is one mark per candidate for the whole workspace, not per
job or per person. The candidate page reads API times as local time, so "Last
updated" is wrong by the time zone.

## Batch 13 — 2026-12-19 — Times are shown and stored as the right moment

The API sends UTC times without a zone, and browsers read them as local time. The
web client now marks them as UTC in one place, for every screen that uses it.
Interview times sent with a zone are converted to UTC before they are stored;
rescheduling used to drop the zone. An unreadable time is refused with 422.

| Check | Result |
| --- | --- |
| `pytest tests/test_review.py` | 31 passed |
| `pytest tests/test_graphql.py tests/test_interview_db.py` | 42 passed, 2 failed |
| `pytest tests/test_graphql.py`, repeated | 2 to 4 failed, the same tests on the previous commit |
| `npm run build` | exit 0 |
| `npx playwright test`, production build, real API and Postgres | 58 passed, 1 failed |
| The failed test and the time tests, 4 times each | 12 passed |

The browser failure is an older bug, reproduced by delaying one response: in the
AI copilot, a question sent before the conversation list has loaded disappears
from the screen. Not fixed here.

Also found, not fixed: scheduling an interview from the interviews page sends
`type` where the API requires `interview_type`, so the API answers 422. Saving an
edited interview calls the same create request. Interviews rescheduled earlier
with a non-UTC offset keep their wrong time.

## Batch 14 — 2026-12-20 — Interviews can be scheduled and edited

Scheduling sent the type under a name the API refuses, and editing sent a second
"create". The API also ignored duration, interviewers, place and notes.

- `POST /interviews/` keeps those details and links the matching application.
- New `PUT /interviews/{id}` changes an interview until it starts (409 after).
  The candidate and the job cannot change.
- The form no longer resets while someone is typing or when a save is refused.
- The candidate page uses the same form. It used to hide the refusal behind
  "will be available soon". "Reschedule" on the interview page opens the form.
- Interviewers are stored as names; the recruiter report matches them to users.

| Check | Result |
| --- | --- |
| `pytest tests/test_review.py` | 32 passed |
| `pytest tests/test_analytics.py` | 10 passed, 1 new |
| `pytest` interview database, default deny | 31 passed |
| `pytest` analytics, unprotected services | 8 failed, the same 8 on the previous commit |
| `npm run build` | exit 0 |
| `npx playwright test`, production build, real API and Postgres | 61 passed, 4 failed on an ambiguous selector in two new tests |
| Interview and candidate tests after correcting the selector | 22 passed |

Limits: nobody is notified and no calendar is updated. Two people with the same
name are not told apart in the recruiter report. The interviews page lists the
20 latest only. Found, not fixed: "Cancel" on the interview page calls a route
that does not exist and reports success.

## Batch 15 — 2026-12-20 — Stable landing page and main screens

- Next.js 15.5 and React 19. `npm audit --omit=dev`: 5 advisories before, 0 now.
- CI, images and compose built an abandoned app. They now build `backend/` and
  `frontend/`; production runs migrations first.
- Team was kept in memory and always empty. It now reads and writes real accounts.
- Administration refused every admin and held invented figures. Replaced by the
  real activity log and, for the operator, website messages.
- Settings turned on a 2FA that sign-in never checked, and "off" did nothing.
  Both now work. Controls without an effect are gone.
- People were signed out after 30 minutes. The session is now renewed.
- A suspended person could reactivate themselves or use SSO. Both are refused.
- 60 requests a minute left pages empty after about 12 screens. Now 300.
- Screens outside the product registry are closed, Assessments and Coding
  sessions included. The landing picture was retaken to match.

| Check | Result |
| --- | --- |
| `npx tsc --noEmit`, `npm run build`, standalone build | exit 0 |
| `npx playwright test --project=desktop`, standalone server, real API and Postgres | 49 passed |
| `npx playwright test --project=phone` | 34 passed |
| Crawl of 24 public pages | no broken link, no script error |
| `pytest`, about half of the files (see the correction) | 1192 passed, 116 failed |
| The failing files of that half, here and on `94a0675` | the same 95 fail on both |
| `docker compose config`, dev and production | valid |

Correction (Batch 16): this batch first said that all files but one had run. One
half had stopped at a collection error. The first full run, made in Batch 16 after
some of its fixes, gave 2450 passed, 303 failed, 163 errors.

Limits: no Docker image was built and no workflow was run. CI stays red: old
tests fail (removed routes, withheld features), `test_job_queue.py` hangs, and
`ruff` fails. The refresh token is kept in localStorage; an httpOnly cookie would
be safer. Mail needs a server. Many closed services still keep data in memory.

## Batch 16 — 2026-12-20 — A test suite and CI that mean something

Faults found while making the suite pass, all fixed:

- `/global-search` and `/search` returned three invented interviews to every
  customer and no real record. They now read the caller's workspace. The search
  box in the app was not affected: it uses the candidate and job lists.
- Each GraphQL request kept a database connection (6 requests, 6 kept; now 0),
  and a query with two fields failed on Postgres.
- A customer's own admin could grant themselves billing credit or a refund. Now
  operator only. Older billing routes shared one account: withheld (501).
- A damaged resume deleted the previous one, then crashed. Now 422, old one kept.
- With the queue's broker down, one request blocked the whole API. Now 503.
- Job templates always answered 404. Candidate changes were missing on the timeline.

Tests: 274 tests of the old demo API were removed; they expected demo records and
open admin routes. `test_refusals.py` states what those routes answer now.

CI: the test job ran the old root `tests/` with the wrong requirements, without
tables, and `aiosqlite` was not listed. It now migrates and runs `backend/tests`.

| Check | Result |
| --- | --- |
| `pytest`, 112 files in 4 parts, CI settings, new migrated databases | 2728 passed, 3 failed, 1 skipped |
| Those 3 relied on leftover rows; their file after the fix, empty database | 55 passed |
| `pytest tests/` in one process as CI does, new migrated database | not finished: 648 passed, 0 failed, then stopped at 23% because the computer ran low on memory |
| `npx playwright test`, desktop and phone, standalone build | 83 passed |
| `ruff check backend --select E9,F63,F7,F811,F82`, `npm run lint`, `npx tsc --noEmit` | exit 0 |

Limits: no workflow was run on GitHub and no Docker image was built. CI does not
check the full style rules (5,704 findings in the repository), formatting (382
files) or mypy. Search history and analytics are kept in memory. Search reads the
newest 2,000 records of each kind.

## Batch 17 — 2026-12-24 — No token for another person, none in a URL

PR 3 passed CI on GitHub (run 50616007194), images and browser tests included.

- Joining a collaboration room returned an access token for the user id in the
  request, to any signed-in user. The account routes look a user up by id only,
  so it reached other tenants. The rooms are withheld (501) and their code
  removed: the room socket could never open and no screen used it (SEC-29).
- WebSockets sign in with their first message. A token in the URL is ignored
  (SEC-23). No ticket store is needed.
- The page's ping had a form the API did not know, so its answer never came and
  the page dropped the connection after 35 seconds. Corrected.
- The chat confirmed interviews that did not exist and gave fixed texts about pay
  and benefits; the interview coach gave prepared questions. Without a model they
  now answer 503. Scheduling by chat is withheld.

| Check | Result |
| --- | --- |
| Token for another person, before the fix | reproduced: 200 with `sub` of the other user |
| `pytest`, every file, 8 files per process, CI settings, migrated Postgres 17 | 2728 passed, 1 skipped |
| `npx playwright test`, desktop and phone, production build, real API and Postgres | 85 passed |
| `npm run lint`, `npx tsc --noEmit`, `npm run build`, `ruff` (CI rules) | exit 0 |

One group of files was stopped by the computer for lack of memory and was run
again in full. A first browser run failed (60 tests) because the test API was
started with a wrong `CORS_ORIGINS`.

Limits: this batch has not run on GitHub. No part of the app publishes live
events yet, so "Live" means connected only. Chat and coach were not run with a
real model. API keys made with a stolen token would still be valid; if this code
was ever deployed, review them.

## Batch 18 — 2026-12-25 — Plans and tickets are stored, and the calendar stops inventing

- A customer's own admin could move the workspace to any plan, or suspend it. The
  plan was kept in memory, so a restart put every customer back on the free plan
  and its limit of 50 candidates. Both are now operator only and stored (SEC-30).
- `/tenants/current` always answered 404: the routes were mounted under a doubled
  path. Corrected. Its billing summary used an invented overage price and an
  invented storage figure; both are removed.
- Deleting a workspace is operator only, and refused while it has accounts.
- Support tickets are stored in tables. Only support staff can assign one.
- The calendar invented meetings (12 for 8 people without a calendar).
  Interviewer availability did too, and shared one list between customers
  (SEC-31). All withheld (501), as are workspace settings and branding: nothing
  read them, so switching "AI" off had no effect.
- AI copilot: a question sent before the conversation list arrived disappeared
  from the screen (found in batch 13). Fixed, with a test that delays the list.

| Check | Result |
| --- | --- |
| Plan change by a customer admin, before the fix | reproduced: 200, `enterprise` |
| Migration 0007 on Postgres 17: up, down, up | done; `alembic check` reports only an older `users.email` index |
| `pytest`, all 113 files, new migrated database for each group | 2737 passed, 1 skipped, counting the two files below after their fix |
| `npx playwright test`, before the copilot fix | 84 passed, 1 failed (the copilot fault) |
| The new copilot test on the old build | failed, as it should |
| `npx playwright test`, desktop and phone, new production build, real API and Postgres | 87 passed |
| `npm run lint`, `npx tsc --noEmit`, `npm run build`, `ruff` (CI rules) | exit 0 |

Four tests failed in the first full run. Three in `test_features.py` relied on rows
left by other files and now create their own; one used a database mock without a
count. Local runs need a Redis on port 6379, as in CI: without one each
connection attempt waits 2 to 4 s.

Limits: a suspended workspace keeps its access, and only adding one candidate
checks the plan limit (imports, GraphQL and members do not). Tickets have no
screen and nobody is notified. This batch has not run on GitHub.

## Batch 19 — 2026-12-25 — The plan limit holds for every way to add

Batch 18 ran on GitHub and passed, migration 0007 and images included (run
51732857955).

Only adding one candidate checked the plan. Imports, GraphQL, members, new jobs,
cloned jobs and jobs from a template did not. All of them now use one check and
answer 402 with a sentence the app shows. A CSV file fills the room that is left
and names each row it left out.

A seat is a staff account that can sign in. Removed members and candidates do not
take one, so removing a member frees the seat, and giving access back needs one.

| Check | Result |
| --- | --- |
| `pytest tests/test_plan_limits.py`: each way to add, at the limit and without one | 10 passed |
| `pytest`, all 114 files in one clean run, new migrated database for each group | 2747 passed, 1 skipped |
| `npx playwright test`, desktop and phone, production build, real API and Postgres | 87 passed |
| `ruff` (CI rules) | exit 0 |

Limits: two requests at the same moment can pass the limit by one. A workspace
without a stored plan is on the free one (3 members, 50 candidates, 10 jobs): set
the plan of existing customers before this is deployed, or they cannot add more.
What they already have is kept. A suspended workspace still keeps its access.

## Batch 20 — 2026-12-25 — A suspended workspace loses access

Batch 19 ran on GitHub and passed (run 51740467288).

Suspending a workspace only changed a label. The API boundary now reads the status
on each request, so it holds at once for people already signed in. Sign-in, renewal
and new sockets refuse too, and the app ends the session and says why. The operator
is never locked out. If the status cannot be read, the answer is 503.

The owner asked to push everything, so this went up (`1ec08d2`) before the full
tests ended. They then showed one fault, in a new test and not in the app: it used
a menu link that is folded away on a phone. The browser tests failed on GitHub too
(run 51742401525). The fix is in batch 21.

| Check | Result |
| --- | --- |
| `pytest`, all 115 files, new migrated database for each group | 2755 passed, 1 skipped |
| `npx playwright test`, desktop and phone, production build, real API and Postgres | 88 passed, 1 failed (the test described above) |

## Batch 21 — 2026-12-25 — The operator manages workspaces

`/dashboard/admin/workspaces` lists every customer with its admin, members and plan.
The operator changes the plan, suspends, and gives access back. A workspace older
than the table is listed too; a person who signed up alone is not. Each change is in
the operator's activity log.

An open dashboard socket asks for the workspace status every 30 s and closes when it
is suspended. Each socket asks for itself, so this holds with several servers.

| Check | Result |
| --- | --- |
| `pytest`, all 115 files, new migrated database for each group | 2759 passed, 1 skipped, counting the three groups run again (see below) |
| `npx playwright test`, desktop and phone, production build, real API and Postgres | 93 passed |
| A real socket against the running API while its workspace is suspended | closed with 1008 after 27 s; the socket of another workspace stayed open |
| `npm run lint`, `npx tsc --noEmit`, `npm run build`, `ruff` (CI rules) | exit 0 |

The first browser run found a real fault: the screen crashed for the operator,
because the app's type for the list of plans did not match the API. The type, the
screen and the shared store are fixed. The new test for open sockets shared one
database connection between two tasks and failed most of the time; it no longer uses
one. Its group ran again, and so did two groups whose database already existed.

Limits: the API boundary reads the database once more for each signed-in request.
The list has no pages. Suspending a workspace does not stop its billing.

## Batch 22 — 2026-12-25 — No invented match, no empty duplicates

Matching a candidate with jobs, or a job with candidates, always answered zero
matches and compared nothing. The candidate page turned that into a score of 0 and
"No match: Not a fit for this role", for every person. Both routes are now withheld
(501). The page no longer asks, and its Score tab and match figures are gone: the
API never sent a real one. The browser tests now fail if a screen they visit calls a
withheld route.

The 15 hyphenated service directories each held one empty file. They are removed.
The audit called them near-duplicates with logic; that was wrong and is corrected.

The checks are those of batch 21, run once on the final code of both batches. An
earlier full run was stopped at group 14 of 20 because the code changed. One test
had failed in that group (`test_refusals.py` or `test_regions.py`, the name was not
kept) while the computer was out of memory. The group passed when run again.

Limits: other API answers are still invented (enrichment status, interview feedback
score, compliance report). No open screen calls them; they are backlog item 25. The
old score card component is still in the code, and no screen uses it.

## Batches 23 to 25 — 2026-12-26 — Interview guides, consented sharing, a wider vision

**23.** The remaining invented answers of backlog item 25 are withheld (501): job
analytics, candidate enrichment, interview feedback (always 8.2), compliance check
and report, and the four AI screening routes.

**24.** A job has an interview guide. AI drafts it through CENTRAL-BRAIN from the
title, description and criteria, or a person writes it. Word rules warn about
protected topics and criteria without a question. Nobody uses a guide until a named
person approves it. The review screen shows the questions under each criterion.
`shared/brain/tasks.py` now drives every AI task, resumes included.

**25.** A person shares confirmed claims by a code with an end date, sees who opened
them, and stops at any time. Employers open them in "Shared with us". Erasing an
account now also erases resumes, claims and shares; before, they were left behind.

`docs/product/VISION.md` proposes a wider direction for the owner to accept or
change. Decisions are in ADR 0014. Migration 0008.

| Check | Result |
| --- | --- |
| `pytest`, all test files in parallel groups | 2786 passed, 1 skipped, 1 failed: `test_compliance_check` still expected the invented answer |
| The corrected test and 6 of the 7 other files of its group, run again | 197 passed |
| `npx playwright test`, desktop and phone, production build, real API and Postgres 17 | 100 passed |
| Migration 0008 on Postgres 17, down and up; resume tests on Postgres | passed |
| `npm run lint`, `npx tsc --noEmit`, `npm run build`, `ruff` (CI rules) | exit 0 |

Screenshots found a fault the tests had missed: dates read "Invalid Date" on the new
screens and on the resume page, because a time zone was added twice. Fixed, and the
browser tests now check these dates.

Limits: no real model has drafted a guide; the tests use a stand-in, and the browser
tests cover only a guide written by hand. Production refuses AI drafts until the owner approves
(ADR 0013). The word rules miss things. A shared claim is not verified by anyone.
Nobody outside the project has used either feature.

### First attempt at a real guide draft — 2026-12-26

`scripts/live_guide_check.py` sends one invented job through the real app to a
throwaway CENTRAL-BRAIN. Run `run_ab9dbaedb9ef4740b09faf352aac6ccb` reached the
platform and tried three routes. No draft was made: the OpenCode allowance was spent
for two of them, and the third model was unavailable. Backlog item 26 stays open.

It showed a gap: the platform put the run off for 70 minutes, and AIROS still said
only "running". The platform reports when it will try again; AIROS does not read it.

The first try stopped before any AI call, because the sign-in boundary could not reach the
database. `live_resume_check.py` had the same fault. Both scripts are changed; the
resume script was not run again.

### A postponed AI run says so — 2026-12-26

CENTRAL-BRAIN reports when it will try a postponed step (`availableAt`). AIROS now
stores it (`waiting_until`, migration 0009) and shows it for interview guides and
resumes. On the job page a person can write the guide by hand instead. A pause under
30 seconds is not shown. An old "not reachable" message now goes away when the
platform answers again; before, it stayed until the run ended.

| Check | Result |
| --- | --- |
| `pytest`, all test files, migrated Postgres for each group | 2788 passed, 1 skipped |
| `npx playwright test`, desktop and phone, production build | 104 passed |
| The 10 guide and sharing browser tests, after a last layout fix | 10 passed |
| Migration 0009 on Postgres 17, down and up; lint, tsc, build, ruff | passed |

A screenshot showed the message one word wide on a phone. Fixed, and the browser
test now checks its width.

Limits: the tests write the platform's answer themselves. The field was read in the
platform's source, not yet seen in AIROS from a real postponed run.

## Batch 26 — A candidate reads the decision and answers — 2026-12-26

An employer opens a recorded decision with a link. The candidate reads the recorded
reason, the evidence and the gaps without an account, and answers once. A named
person replies. Answers without a reply show on the home page. Migration 0010, ADR 0015.

`scripts/ci-local.sh` runs the CI checks in a throwaway container made from the local
runner image. It registers no runner, because this repository is public (ADR 0016, proposed).

| Check, on `e796f4a` in that container | Result |
| --- | --- |
| `pytest tests/`, migrated Postgres 17 | 2795 passed, 1 skipped |
| Migrations, ruff (CI rules), lint, tsc, build | passed |
| Browser tests | not run: the computer ran low on memory as they started. Left to GitHub CI |

The decision letter browser tests passed (4, desktop and phone) before the first commit.
The home page change came later and has no browser run yet. The browser test found that
first-time visitors were refused for a missing CSRF cookie; fixed.

A second real guide run, `run_cddd37d79273481e9377111f217f1355`, gave no draft: the
allowance was spent again and the third model was unavailable. AIROS did show the
platform's real retry time. Backlog item 26 stays open.

## Batch 27 — Erasing a person, with proof — 2026-12-26

Backlog 14. `docs/engineering/PRIVACY_REVIEW.md` lists what is kept, what erasure does
and what is still open. A data request answered "completed" after emptying six fields;
interviews, messages, evidence, decisions and the resume file stayed. Every path that
removes a candidate now uses `shared/gdpr/candidate.py`. Erasing an account also
removes its assistant chats, its personal API keys, and its email address in the audit trail.

`tests/test_candidate_erasure.py` fills every table that leads to a candidate, erases,
and searches the whole database. With one table left out of the code, it failed and
named that table.

| Check | Result |
| --- | --- |
| 44 related test files, migrated Postgres 17 | 1187 passed, 1 skipped, 3 failed |
| The files with failures, and the erasure and bulk tests, after the fix | passed |
| ruff (CI rules) | passed |
| Full suite and browser tests | not run locally: Docker was down. Left to GitHub CI |

Limits: copies in CENTRAL-BRAIN, backups, sent email and webhook receivers are not
reached. Nothing has a time limit. Erasing also removes the decision record.

## Batch 28 — A complete export of a candidate — 2026-12-26

Backlog 28. The export now reads the rows that erasure deletes, from one shared list,
and says what it leaves out. It no longer accepts csv or pdf, which gave JSON anyway.

| Check | Result |
| --- | --- |
| `test_candidate_erasure.py`, `test_compliance.py`, SQLite | 20 passed |
| Postgres, full suite, browser tests | not run locally: Docker was down |

Limits: no screen, and the export is written for a computer. Free text can still name another person.

## Batch 29 — A person takes a copy and erases their account — 2026-12-26

In Settings, a candidate downloads their data and erases their account with their
password. Staff cannot: their employer's workspace manages the account. Erasing now
also removes assessment sessions and support tickets, which stayed before. The invented
policy and retention answers of the compliance API are withheld (501). Two outdated
sentences on the public trust page are corrected.

| Check | Result |
| --- | --- |
| Batch 28: erasure, export and GDPR tests, migrated Postgres 17, before this change | 58 passed |
| Refusal, compliance, GDPR and sharing tests, same Postgres | 173 passed |
| `test_own_account.py`, `test_candidate_erasure.py`, compliance, SQLite | 29 passed |
| Sign-up, sharing and support tests (27), and all of `test_all_endpoints.py` (76), SQLite | passed |
| `tsc`, eslint on the changed files, ruff (CI rules) | passed |
| Full `pytest` suite, migrated Postgres 17, three parallel groups | 2810 passed, 1 skipped, 3 failed: two old tests expected the invented policies, and the new account-table test filled tables that no migration creates |
| The three files with failures, corrected, run whole | passed |
| Lint, `npm run build`, ruff (CI rules) | passed |
| `npx playwright test`, desktop and phone, production build | 110 passed, 2 failed: the new test expected other words for a refused sign-in |
| `workspace.spec.ts` after correcting those words | 18 passed |

Redis was not running for these checks; Docker did not answer. GitHub CI has it.

Limits: not tested with people. An open session elsewhere works for up to 30
minutes after erasure. An SSO account has no password to confirm with.

## Batch 30 — An ended account loses access at once — 2026-12-26

A token stays valid for 30 minutes. An account that was erased, or a member whose access
was removed, could use the API until then on another device. The API boundary and the
live-update connections now also ask whether the account still exists and is active, as
they already did for a suspended workspace. That is one more database read per request.

Most backend tests sign tokens for people who are not in the database, so `conftest.py`
replaces this one question for them. Tests marked `real_accounts` ask the database. The
two live AI checks now create the account they use; they were not run.

| Check | Result |
| --- | --- |
| Full `pytest` suite, migrated Postgres 17, three parallel groups | 2817 passed, 1 skipped |
| `npx playwright test`, desktop and phone, production build | 112 passed |
| `workspace.spec.ts` after adding a second device to the erasure test and correcting the text of the team screen, new build | 18 passed |
| Lint of the changed files, ruff (CI rules) | passed |

Limits: a role change and a password reset can still take 30 minutes to reach an open
session. An open live-update connection closes within 30 seconds. A request already
being answered at the moment of erasure is not stopped.

## Batch 31 — A standard name for a skill, with the rule that found it — 2026-12-26

Backlog 4. Each skill read from a resume is looked up in ESCO 1.2.1 and in the software
names of the O*NET 31.1 Database. The person sees the standard name, its source and the
rule, or that none was found. Whole names only: no similarity score, no AI. A correction
is looked up again. The page shows the credits that both sources ask for. ADR 0017.

| Check | Result |
| --- | --- |
| Migration 0011 up, down and up again, Postgres 17 | passed |
| Full `pytest` suite, migrated Postgres 17, three parallel groups | 2834 passed, 1 skipped |
| `npx playwright test`, desktop and phone, production build | 114 passed |
| `tsc`, lint of the changed files, `npm run build`, ruff (CI rules) | passed |
| The page, desktop and phone, in screenshots | read, no defect seen |

Limits: the share of real skills that get a name is not measured. In a try with 51 common
words, AWS, Leadership and Teamwork had none, and "Spark" found another language with the
same name. The names are not shared with employers and not used for matching. The page is in
English only. Redis was not running locally.

## Batch 32 — A transcript that the candidate agreed to, and evidence that quotes it — 2026-12-27

Backlog 12. The candidate says yes or no through a one-time link, without an account. Only
after a yes can a person add a written transcript. Evidence can quote it, and the quote
must be in it. Withdrawing deletes the text and every quote, also after a decision. ADR 0018.

Removed: the "Add notes" button, which did nothing, and `GET /interviews/{id}/transcript`,
which always gave an empty text. Speech to text and an AI summary are backlog 30.

| Check | Result |
| --- | --- |
| Migration 0012 up, down and up again, Postgres 17 | passed |
| Full `pytest` suite, migrated Postgres 17, three groups | 2837 passed, 1 skipped, 1 failed: the list of reviewed public routes did not have the two new ones |
| `test_default_deny.py` after adding them, with the transcript tests | 17 passed |
| `npx playwright test`, desktop and phone, production build | 120 passed |
| `tsc`, `npm run build`, lint of `src` (no errors), ruff (CI rules) | passed |
| The candidate's page and the interview page, in screenshots | read, no defect seen |

An earlier browser run had one failure in the decision letter test: it clicked the last link
with the candidate's name, which can be another application. The test now looks in the right
section. The first try at the full `pytest` suite was stopped because memory ran out.

Limits: not tested with people. Whoever holds the link can answer. Nobody has reviewed the
consent wording as a lawyer. There is no time limit on a transcript.
