# ADR 0010 — Cross-system retention and deletion contract

- Status: Accepted
- Date: 2026-12-14
- Related: 0009, 0013

## Context

Candidate data can exist in many places. A deletion that clears the database
but leaves a model provider log is not a deletion. The CENTRAL-BRAIN platform
keeps run inputs, step outputs and events and offers no per-run deletion
endpoint. Confirmed in its source on 2026-12-15 (commit `3b2cdce`): only
`agent.text` events and finished webhook deliveries are pruned, after 30 days by
default.

## Decision

1. Every place that holds candidate data is listed, with an owner and a
   deletion method:

| Place | Owner | Deletion |
| --- | --- | --- |
| `resume_documents`, `resume_extractions`, `resume_claims` | AIROS | `DELETE /api/v1/resumes/{id}` erases all derived rows |
| `brain_webhook_receipts`, `brain_erasure_obligations` | AIROS | Receipts are bounded; obligations are kept as evidence of the gap |
| Platform run input, step output, events | CENTRAL-BRAIN | Not available yet; recorded as an obligation |
| Application logs | AIROS | No raw resume text; identifiers only |
| Backups | Operator | Retention policy; restore test pending |
| Redis cache | AIROS | Key-scoped TTL; never the only copy |
| Model provider logs | Provider | Contract and retention window must be chosen before production |

2. Resume text leaves AIROS only after email, phone and link redaction.
3. In production, a run that carries personal data is refused until the platform
   can delete one run (ADR 0013).
4. No candidate data is used to train a shared model.

## Consequences

- The obligation table makes the gap measurable instead of assumed.
- Closing this ADR needs a platform deletion endpoint and a provider contract.
