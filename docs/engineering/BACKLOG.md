# Execution backlog

Ordered by dependency, not by wish. A story moves only when its dependency is
met. Status words: planned, in progress, verified, blocked.

| # | Story | Pain point | Depends on | Release gate | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Configure a CENTRAL-BRAIN development project and record one real run id | PP-003 | platform access | G2 | verified |
| 2 | Check `shared/brain/contracts.py` against the platform source and fix every field | PP-003 | platform source on disk | G2 | verified |
| 3 | Resume slice: candidate review screen that shows quote evidence and lets the owner correct a claim | PP-003 | 1, 2 | G7 | implemented, not tested with people |
| 4 | Skill normalization to ESCO/O*NET labels, with the matching rule recorded | PP-003 | 3 | G7 | done, share of skills matched not measured |
| 5 | AI migration matrix for every remaining capability | — | 2 | G0 | done: `docs/audit/AI_MIGRATION_MATRIX.md` |
| 6 | Isolated assessment runner as a separate service (container, no network, limits) | PP-006 | infra approval | G6 | blocked |
| 7 | Versioned rubrics and hidden tests, referenced by result | PP-006 | 6 | G6 | blocked |
| 8 | No open screen depends on a withheld route; matching withheld, invented match scores removed | PP-016 | none | G5 | done |
| 9 | Persist support and tenant stores to tables; withhold the invented calendar | PP-011 | none | G4 | done |
| 10 | Retire the 15 hyphenated duplicate service directories | — | 9 | G0 | done |
| 11 | Remove dev routes from the production build | — | none | G1 | verified |
| 12 | Interview evidence: consented transcript, and evidence that quotes it | PP-012 | none | G7 | done, not tested with people |
| 13 | Opportunity ingestion with source, freshness and duplicate rules | PP-004 | none | G7 | planned |
| 14 | Privacy review of the resume slice and a deletion proof | PP-016 | 1 | G8 | done in code: `PRIVACY_REVIEW.md`, `tests/test_candidate_erasure.py`. Not read by a lawyer; its open gaps stay open |
| 15 | Design-partner pilot: measure time per application and reviewer agreement | PP-002 | 3, 13 | G8 | planned |
| 16 | Review existing accounts in tenant `default`: role, and a tenant for each person | PP-016 | owner decision | G1 | planned |
| 17 | Withhold chat "schedule interview" and the fixed interview-coach questions | PP-016 | none | G3 | done |
| 18 | No access token in the WebSocket URL (sent as the first message) | — | none | G1 | done |
| 19 | Invite an employer account: operator creates the tenant and its first admin | — | 16 | G7 | planned |
| 20 | HIRE-004: public job list and application intake, with consent and rate limits | PP-004 | 19 | G7 | planned |
| 22 | Apply the plan limit to imports, GraphQL and members, not only to one candidate at a time | — | 9 | G4 | done |
| 23 | Make a suspended workspace lose access | — | 9 | G4 | done |
| 24 | A screen where the operator suspends a workspace and sets its plan; close open sockets | — | 23 | G4 | done |
| 25 | Withhold the other invented API answers: enrichment status, interview feedback score, compliance report and checks. Then search every router for more | PP-016 | none | G3 | done; also job analytics and AI screening |
| 26 | Draft one interview guide with a real model and record the run id | PP-012 | 1 | G2 | tried twice on 2026-12-26, no draft: the free allowance was spent both times |
| 27 | Show a candidate the decision, its reason and its evidence, and let them answer (HIRE-005) | PP-005, PP-016 | none: a link needs no account | G7 | done, not tested with people |
| 28 | Export everything AIROS keeps about a candidate, not only the record and the profile | PP-016 | 14 | G8 | done, API only |
| 29 | A person erases their own account from a screen, and can take a copy first | PP-016 | 14 | G8 | done, not tested with people |
| 30 | Turn interview speech into text, and draft a summary with AI | PP-012 | 21, and the owner chooses a speech service | G7 | planned |
| 21 | Delete one run on the platform side, then close ADR 0013 | PP-016 | platform repository owner | G8 | blocked |

## Rules

- One real run shows that a path works. It is not a measure of accuracy.
- Story 6 needs an infrastructure decision and owner approval. Do not run
  candidate code on the API host while waiting.
- A story is done when its user-visible behaviour is checked, not when the code
  compiles.
