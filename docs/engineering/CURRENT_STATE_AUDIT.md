# AIROS — Current State Audit (Phase 0)

- Date: 2026-12-13
- Branch: `airos/phase0-baseline-failclosed`
- Baseline HEAD: `c480117` (`master`, clean working tree)
- Auditor: implementation agent
- Scope: repository behaviour, not intentions. Every claim below was read from code.

> `01_MASTER_BLUEPRINT.md` was not present in the repository and was not supplied
> with the task. The implementation prompt was used as the authoritative scope.
> Findings in this document are verified against code and must be re-checked
> after any merge.

## 1. What exists

| Area | Evidence | Note |
| --- | --- | --- |
| Backend | `backend/main.py` imports ~60 routers with `include_router_safe` | One FastAPI app, many "services" as sub-packages |
| Frontend | `frontend/src/app/**/page.tsx` → 79 pages | Next.js 14.2 App Router |
| Data | SQLAlchemy 2 + SQLModel + asyncpg; Alembic in `backend/alembic` and `backend/migrations` | Two migration roots |
| Queue | Celery + Redis configured in settings | No durable outbox found |
| AI | `backend/shared/ai/llm_router.py`; OpenAI + Anthropic SDKs optional | Mock fallback was the default |
| Tests | `backend/tests` (~90 files) with SQLite fixtures | Run against SQLite, not PostgreSQL |
| Infra | Docker Compose, Helm, k8s, infrastructure/ (Terraform) | Not executed in this audit |
| CI | `.github/workflows` (not re-run here) | Status unknown; not validated by this audit |

## 2. Structural findings

1. **Duplicate service packages.** Both hyphen and underscore variants exist and
   are near-duplicates: `ai-orchestrator`/`ai_orchestrator`,
   `api-gateway`/`api_gateway`, `auth-service`/`auth_service`,
   `billing-service`/`billing_service`, `candidate-service`/`candidate_service`,
   `compliance-service`/`compliance_service`,
   `interview-service`/`interview_service`, `job-service`/`job_service`,
   `notification-service`/`notification_service`, `ppe-service`/`ppe_service`,
   `resume-service`/`resume_service`, `tenant-service`/`tenant_service`,
   `vector-search-service`/`vector_search_service`,
   `workflow-engine`/`workflow_engine`. Only the underscore variants are mounted.
   Correction, 2026-12-25: the hyphenated directories were not near-duplicates.
   Each held one empty `__init__.py`. They have been removed.
2. **Two migration trees** (`backend/alembic`, `backend/migrations`) plus
   `alembic.ini` at the repository root. One authority must be chosen.
3. **In-memory state in production paths.** `backend/apps/ppe_service/main.py`
   keeps sessions in a module dict; the vector store and resume store are also
   in-memory (claimed in prior docs, still visible in code paths).
4. **Maturity claims in docs are far ahead of verification.** README describes
   15 microservices, Kafka, Elasticsearch and "autonomous hiring"; no Kafka use
   is reachable from `main.py` routing.

## 3. Security findings (verified)

| ID | Finding | Severity | Status after this batch |
| --- | --- | --- | --- |
| SEC-001 | `CodeSandbox` ran candidate code with `subprocess` on the API host, no network/FS/CPU isolation | Critical | Execution now OFF by default; refuses to enable in production |
| SEC-002 | `POST /api/v1/auth/sso/{provider}` returned `sso_token_<provider>` as a bearer token with no validation — an authentication bypass | Critical | Endpoint now returns 501; real flow is `/api/v1/sso/...` |
| SEC-003 | PPE sessions were global; any tenant could read or drive another tenant's session by id | High | Sessions bound to tenant + owner; cross-tenant → 404, no id echoed |
| SEC-004 | PPE "execution" awarded up to full marks for any code containing `def ` — fabricated test results | High | Removed; returns 503 `assessment_execution_unavailable` |
| SEC-005 | Demo account and demo billing data seeded on every startup | High | Gated by `DEMO_ENABLED` (now False) and blocked in production |
| SEC-006 | `/api/v1/auth/admin/seed-demo` had no auth or environment gate | High | Requires admin; 404 in production or when demo is off |
| SEC-007 | Public landing page showed invented testimonials, invented customer logos, and invented metrics (125,000 candidates, 95% matching accuracy) | High (trust) | Replaced with truthful content and labelled concept previews |
| SEC-008 | JSON-LD emitted a fabricated `aggregateRating` (4.8 / 120) | High (trust) | Removed |
| SEC-009 | LLM router silently returned mock text whenever a provider failed | High | Mock OFF by default, never in production, always marked `"mock": true` |
| SEC-010 | Mail defaults to `MAIL_MOCK_MODE=true`; password reset can silently not send | Medium | Documented; not changed in this batch |

Further known risks not yet fixed (tracked in the registry):

- No row-level security in PostgreSQL; isolation depends on application filters.
  Cross-tenant tests exist for some routes, not all.
- `SESSIONS_DB` and other in-memory stores do not survive restart or scale
  across workers.
- Billing has a mock mode; no live provider is configured in this repository.
- No evidence yet of a working outbox for async tasks.

## 4. AI and assessment truthfulness

- `LLMRouter` supports OpenAI and Anthropic. Embeddings are OpenAI-only.
- "Mock embedding" is a hash-based vector, not an embedding. With mocks off it
  is unreachable.
- `shared/coding/sandbox.py` has no container, no resource limits beyond a
  timeout, no network restriction and no non-root user. It is a development
  tool, not an assessment runner. See `RUNNER_SECURITY.md`.
- No versioned rubric, hidden-test suite, reviewer sign-off or appeal record was
  found for assessments.

## 5. Frontend findings

- 79 app routes, including `dev/*` and `graphql/playground` (must not ship to
  production).
- Landing page and metadata made claims the code cannot support.
- Public footer linked Privacy/Terms to `/` (dead end).
- Header had no products/trust/how-it-works navigation.

## 6. Baseline test evidence

Environment: Windows 11, Git Bash, Python 3.14.10 (repository pins Python 3.12
dependencies; a full install was not reproducible here). A minimal virtualenv
was created at `backend/.venv` with pytest, pydantic, pydantic-settings,
fastapi, sqlalchemy, sqlmodel, greenlet, asyncpg, aiosqlite, python-jose,
passlib, httpx, email-validator, pytest-asyncio.

Commands and results:

```
cd backend
.venv/Scripts/python -m pytest tests/test_fail_closed_guards.py -q -p no:cacheprovider
→ 15 passed  (exit 0)

cd frontend
npm ci --no-audit --no-fund
→ 803 packages added (exit 0)
```

The full suite was **not** run: its dependencies are pinned for Python 3.12 and
the pinned set does not install cleanly on this machine's Python 3.14. This is a
real blocker for "baseline tests pass" and is recorded as B-001.

## 7. Prioritised backlog (next 10)

| ID | Story | Priority | Status |
| --- | --- | --- | --- |
| AI-001 | No mock model output in production; explicit unavailable state | P0 | Done (guards + tests) |
| SEC-001 | Disable host code execution until an isolated runner exists | P0 | Done (gate + tests) |
| ASSESS-001 | Tenant- and owner-scoped assessment session access | P0 | Done (helper + tests) |
| SEC-002 | Remove placeholder SSO token endpoint | P0 | Done |
| WEB-001 | Truthful public landing page and metadata | P0 | Done (needs visual review) |
| B-001 | Reproducible Python 3.12 environment and full-suite baseline | P0 | Blocked on environment |
| ASSESS-002 | Durable, versioned assessment sessions and hidden tests | P0 | Not started |
| SEC-011 | Choose one migration tree; remove duplicate service packages | P1 | Packages removed; migration tree not started |
| WEB-002 | Remove `dev/*` and GraphQL playground from production builds | P1 | Not started |
| CAREER-001 | Private career workspace (profile, CV import, corrections) | P1 | Not started |

See `FEATURE_REGISTRY.md` for the canonical status of every product area.
