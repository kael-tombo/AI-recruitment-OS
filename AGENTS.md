# AGENTS.md — working rules for AIROS

These rules apply to every agent or human contributing to this repository.

## Before changing code

1. Read `docs/engineering/CURRENT_STATE_AUDIT.md` and
   `docs/engineering/FEATURE_REGISTRY.md`.
2. Confirm `git status` is clean or you understand the existing changes.
3. Find the current behaviour in code. Do not trust README or old reports.

## Non-negotiable rules

- Never fake AI output, test results, provider availability, metrics or customer
  proof. Production fails closed.
- No model makes a final hiring decision. A person records the decision and the
  reason.
- Candidate code is untrusted. Do not enable execution without a verified,
  isolated runner (`docs/engineering/RUNNER_SECURITY.md`).
- Every query and artifact is tenant- and purpose-scoped.
- Public claims must be provable (`docs/adr/0003-public-claims-policy.md`).
- Do not add a page that only looks functional.
- Do not deploy, push, rotate credentials or run paid services without the
  owner's explicit approval.

## Change protocol

- Work on a dedicated branch. Small, coherent commits.
- Update the registry when a capability's status changes.
- Add or update tests for behaviour changes. Run them and record the command and
  the result.
- Append to `worklog.md` at the end of a batch.
- If blocked, write the blocker down and continue with safe work.

## Commands

```bash
# Backend (Python 3.12 environment expected; see B-001)
cd backend
pytest tests/ -q

# Focused security guards
pytest tests/test_fail_closed_guards.py -q

# Frontend
cd frontend
npm ci
npm run build
```

## File map

- `backend/main.py` — router mounting (single API gateway)
- `backend/shared/` — shared domain, AI, auth, security
- `backend/apps/` — per-domain routers; underscore variants are the live ones
- `frontend/src/app/` — routes; `(public)` is the marketing surface
- `docs/engineering/` — audit, registry, threat model, runner rules
- `docs/adr/` — architecture decisions
