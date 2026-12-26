# Architecture decision records

A decision is written down once. Later decisions refer to it instead of
repeating it. A file named `000N-...` is the record; the numbers below are ours.

| Mission number | Decision | File |
| --- | --- | --- |
| ADR-001 | CENTRAL-BRAIN is the AI execution layer | 0004 |
| ADR-002 | AIROS and the platform own separate data | 0004 |
| ADR-003 | Typed Python gateway | 0004 |
| ADR-004 | Signed callbacks and scoped tools | 0005 (boundary), 0007 (webhooks) |
| ADR-005 | Tenant and resource isolation | 0005 |
| ADR-006 | Durable business persistence | 0007, 0012 |
| ADR-007 | Secure assessment infrastructure | 0002 |
| ADR-008 | Real AI and production failure handling | 0001, 0008 |
| ADR-009 | Knowledge and evidence ownership | 0009 |
| ADR-010 | Cross-system retention and deletion | 0010, 0013 |
| ADR-011 | Product availability and feature flags | 0003, 0011 |
| ADR-012 | Incremental modular architecture | 0012 |

| File | Title |
| --- | --- |
| 0001 | Fail-closed capability gates for AI and code execution |
| 0002 | Assessment session access |
| 0003 | Public claims policy |
| 0004 | AIROS calls CENTRAL-BRAIN through a typed Python gateway |
| 0005 | Default-deny authentication boundary |
| 0006 | Withhold a capability instead of inventing its result |
| 0007 | Resume extraction is an ordered, idempotent workflow |
| 0008 | Real AI, explicit unavailability and no false completion |
| 0009 | AIROS owns professional knowledge and evidence |
| 0010 | Cross-system retention and deletion contract |
| 0011 | Product availability comes from one registry |
| 0012 | Incremental modular architecture, no rewrite |
| 0013 | Do not send personal data to a system that cannot delete it |
| 0014 | AI drafts need a named approval, and sharing is a revocable grant |
| 0015 | A candidate reads the recorded decision, not a rewritten one |
| 0016 | Local checks use the runner image, not a registered runner (proposed) |
| 0017 | A standard skill name comes from a stated rule, or not at all |
| 0018 | A transcript needs the candidate's own yes, and a quote must be in it |
