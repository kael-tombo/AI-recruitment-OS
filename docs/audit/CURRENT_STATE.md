# Current state

Date: 2026-12-14. Branch `airos/phase0-baseline-failclosed`.

## Shape

- Backend: FastAPI. `backend/main.py` mounts 62 routers under `/api/v1/*`.
  `backend/apps/` holds both underscore packages (mounted) and a set of
  hyphenated duplicates (15 directories, not mounted; empty, removed 2026-12-25).
- Frontend: Next.js 14 App Router, 79 `page.tsx` routes. Public pages under
  `(public)`, the workspace under `dashboard`.
- Data: PostgreSQL through SQLAlchemy/SQLModel, Redis for rate limiting and
  caching. Alembic lives in `backend/alembic`; the root `alembic/` tree was
  removed in this branch.
- AI: all model calls go through `shared/ai/llm_router.py`. New AI work goes
  through `shared/brain/` to CENTRAL-BRAIN.
- Tests: `backend/tests`, including unit, contract and integration folders.

## What works, as far as this branch checked

- The application imports, mounts its routers and builds.
- Authentication, tenants, candidates, jobs, applications and interviews have
  durable tables and pass an end-to-end flow.
- 128 backend tests pass (see `worklog.md` batch 4).
- The frontend production build passes: 73 of 73 static pages.

## What is contained rather than working

- 48 endpoints answer `501 capability_withheld`.
- Candidate code is not executed.
- Workflow steps are not executed.
- Resume extraction is implemented but has never reached a real model.

## Not inspected

- Deployment manifests beyond a grep, Helm values, Terraform.
- CI workflows end to end.
- Any screen in a browser.
- Backup and restore.
