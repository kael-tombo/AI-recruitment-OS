# Architectural debt

Ordered by what blocks the next story.

| ID | Debt | Effect | Direction |
| --- | --- | --- | --- |
| D-01 | 25+ services keep records in module-level dicts | restart loses state; no second worker | convert to tables, as done for assessment sessions |
| D-02 | 15 hyphenated duplicate service directories | two copies of some logic; unclear owner | retire one at a time after callers move |
| D-03 | Frontend calls old endpoints that now answer 501 | empty screens, no explanation | show the unavailable state and label it |
| D-04 | No isolated code runner | Assess cannot produce a result | separate execution service, not the API host |
| D-05 | No rubric versioning | a score could not be explained | schema before any runner |
| D-06 | Brain contracts written from documentation only | first real run may fail | read the platform source |
| D-07 | Dev routes still reachable (`dashboard/dev`, GraphQL playground) | extra attack surface | exclude in production build |
| D-08 | Two Python environments in the tree (`.venv`, `.venv312`) | unclear how tests are meant to run | record one supported environment |
| D-09 | Legacy analytics, AI and fraud screens have no real data source | dead UI | hide or rebuild |
| D-10 | No outbox or worker for business events | side effects are either inline or absent | add when a real workflow needs it |

## What was not examined

- Frontend bundle size and duplicate dependencies beyond the build output.
- Database index coverage other than the new tables.
- Container and cluster configuration beyond a quick read.
