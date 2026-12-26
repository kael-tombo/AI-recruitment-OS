# Migration matrix

Each row names the target, the action and the reason. Actions: KEEP, REFACTOR,
MIGRATE, ADAPT, EXTEND, REPLACE, DISABLE, REMOVE.

| Component | Current | Action | Target | Evidence / reason |
| --- | --- | --- | --- | --- |
| Auth, tenants, users | FastAPI + tables | KEEP | same | E2E flow passes |
| Candidates, jobs, applications, interviews | FastAPI + tables | KEEP | same | E2E flow passes |
| Default-deny boundary | new | KEEP | same | `test_default_deny.py` |
| LLM router | provider calls in process | DISABLE | all AI through the gateway | ADR 0001, 0004 |
| Brain gateway | new client | EXTEND | tool registration, approvals, events | tools and approvals not built |
| Resume intelligence | new slice | EXTEND | real run, skill normalization | RESUME-004 |
| Assessment sessions | table | KEEP | same | restart test |
| Assessment execution | not built | REPLACE | isolated runner service | ASSESS-003 |
| Coding assessment | in-process executor disabled | MIGRATE | same runner | one execution boundary, not two |
| Analytics legacy endpoints | withheld | REPLACE | measured queries over real tables | no real source now |
| AI orchestrator agents | fixed examples, withheld | REMOVE or MIGRATE | gateway workflows | one agent path only |
| Hyphenated duplicate services | none (15 empty directories removed 2026-12-25) | REMOVED | underscore packages | debt D-02 |
| Root `alembic/` tree | removed | KEEP removed | `backend/alembic` | one migration tree |
| In-memory stores | 25+ services | MIGRATE | tables | debt D-01 |
| Mock Stripe | mock mode | ADAPT | live provider, approved | no paid action without approval |
| SSO mock profiles | mock | REPLACE or DISABLE | real providers | placeholder accounts |

## Order

1. Real platform run (unblocks G2 and G3).
2. Isolated runner plus rubrics (unblocks G6).
3. Persistence for the services a real workflow touches.
4. Retire duplicates.
