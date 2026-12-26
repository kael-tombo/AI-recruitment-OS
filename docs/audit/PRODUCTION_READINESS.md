# Production readiness

Date: 2026-12-15. A gate passes only with evidence in the repository.

| Gate | State | Evidence | What is missing |
| --- | --- | --- | --- |
| G0 Repository truth | partial | audit files, feature registry, ADRs 0001-0013 | registry and code drift on unvisited screens |
| G1 Critical security | partial | SEC-01..10, 14, 16..22 fixed, tests | SEC-11, 12, 13, 15, 23, 24 open; existing accounts in tenant `default` need a review; no dependency or load scan |
| G2 Brain integration | met for development | contract checked against source, real run `run_aa0e6647006d482e814053346cb54f45` | webhook delivery and a platform outage not exercised |
| G3 AI integrity | partial | withheld routes, mock gates, one real resume run | accuracy not measured; chat and interview coaching still return fixed text |
| G4 Data integrity | partial | assessment sessions durable, restart test | many in-memory stores; no restore test |
| G5 Brand and UX | partial | truthful copy; landing and resume pages opened at 360 px without overflow | no accessibility audit; React hydration errors #418 and #423 in the browser console |
| G6 Assessment integrity | not met | execution returns 503, no fake score | no isolated runner, no rubrics |
| G7 Customer workflow | partial | upload, extract, review and delete work in a browser with a real model | synthetic resume only; no employer side; online applications closed |
| G8 Commercial readiness | not met | — | no pilot, no pricing validation, no support process |
| G9 Ecosystem readiness | not met | — | no shared contracts in use |

## Blockers, in order

1. Platform-side deletion of a run. Without it no real resume may be processed
   in production (ADR 0013).
2. Accounts created before 2026-12-15: check their role and tenant (SEC-16, 17).
3. ASSESS-003/005: isolated runner and versioned rubrics.
4. Legacy AI routes that return fixed text (`AI_MIGRATION_MATRIX.md`).

## Honest summary

AIROS has one real AI workflow that works end to end in development, on one
synthetic resume. It is not ready for real candidates, and no assessment can
execute.
