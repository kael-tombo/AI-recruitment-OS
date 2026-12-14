# CENTRAL-BRAIN capability matrix

**Important:** the CENTRAL-BRAIN repository is not on this machine. This table
records what the mission says the platform offers and what AIROS uses. No row
was verified against platform source. Treat every "claimed" row as unverified
until someone reads the code.

| Capability | Claimed by mission | AIROS client support | Verified |
| --- | --- | --- | --- |
| Project auth with an API key | yes | `BrainConfig`, header auth | no |
| Agent registration `PUT /v1/agents/:id/versions/:v` | yes | `BrainClient.register_agent` | no |
| Workflow registration | yes | `register_workflow` | no |
| Tool registration | yes | not implemented | no |
| Durable run submission | yes | `submit_run` with idempotency key | no |
| Run read and events | yes | `get_run`, `iter_events` | no |
| Cancellation | yes | `cancel_run` | no |
| Human approval and redrive | yes | not implemented | no |
| Usage and cost | yes | `UsageView`, unknown cost stays `None` | no |
| Signed callbacks | yes | `sign_payload` / `verify_signature`, timestamp window | no (tested locally) |
| Webhooks | yes | `/api/v1/brain/webhook`, deduplicated | no |
| SSE events | yes | not used by AIROS yet | no |
| Per-run deletion | not stated | not implemented | n/a |
| Inference gateway (`/v1/inference/*`) | proposed only | not used | no |

## What this means

- AIROS can be developed against the documented contract, but a real run may
  fail on any field. That is why the resume slice has not been declared verified.
- Deletion is the blocking gap (ADR 0010, 0013).
- Do not build a second execution engine inside AIROS while these rows are
  unverified.

## Next step

Read the platform source, tick or correct each row, then run one real resume
extraction and record the run id in `worklog.md`.
