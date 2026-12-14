# Execution backlog

Ordered by dependency, not by wish. A story moves only when its dependency is
met. Status words: planned, in progress, verified, blocked.

| # | Story | Pain point | Depends on | Release gate | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Configure a CENTRAL-BRAIN development project and record one real run id | PP-003 | platform access | G2 | planned |
| 2 | Check `shared/brain/contracts.py` against the platform source and fix every field | PP-003 | platform source on disk | G2 | planned |
| 3 | Resume slice: candidate review screen that shows quote evidence and lets the owner correct a claim | PP-003 | 1, 2 | G7 | planned |
| 4 | Skill normalization to ESCO/O*NET labels, with the matching rule recorded | PP-003 | 3 | G7 | planned |
| 5 | AI migration matrix for every remaining capability | — | 2 | G0 | planned |
| 6 | Isolated assessment runner as a separate service (container, no network, limits) | PP-006 | infra approval | G6 | blocked |
| 7 | Versioned rubrics and hidden tests, referenced by result | PP-006 | 6 | G6 | blocked |
| 8 | Candidate-visible unavailable state on every screen that calls a withheld route | PP-016 | none | G5 | in progress |
| 9 | Persist calendar, support and tenant stores to tables | PP-011 | none | G4 | planned |
| 10 | Retire the 15 hyphenated duplicate service directories | — | 9 | G0 | planned |
| 11 | Remove dev routes from the production build | — | none | G1 | planned |
| 12 | Interview evidence: consented transcription and evidence-linked summary | PP-012 | 1 | G7 | planned |
| 13 | Opportunity ingestion with source, freshness and duplicate rules | PP-004 | none | G7 | planned |
| 14 | Privacy review of the resume slice and a deletion proof | PP-016 | 1 | G8 | planned |
| 15 | Design-partner pilot: measure time per application and reviewer agreement | PP-002 | 3, 13 | G8 | planned |

## Rules

- Nothing above 1–4 can claim verified while no real model run exists.
- Story 6 needs an infrastructure decision and owner approval. Do not run
  candidate code on the API host while waiting.
- A story is done when its user-visible behaviour is checked, not when the code
  compiles.
