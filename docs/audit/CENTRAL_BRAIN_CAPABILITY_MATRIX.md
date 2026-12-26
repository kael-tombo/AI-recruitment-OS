# CENTRAL-BRAIN capability matrix

Checked 2026-12-15 against the platform source at commit `3b2cdce`
(`packages/contracts/src/index.ts`, `apps/platform/src/api/app.ts`).

"Live" means AIROS used it against a running throwaway platform, with
`backend/scripts/live_resume_check.py`. "Source" means the code was read only.

| Capability | AIROS client support | Evidence |
| --- | --- | --- |
| Project auth with an API key | `BrainConfig`, header auth | live: run accepted, wrong key gets 401 |
| Agent and workflow registration, immutable versions | `register_agent`, `register_workflow` | live |
| Tool registration | not implemented | source |
| Durable run submission with `Idempotency-Key` | `submit_run` | live |
| Run read | `get_run` | live |
| Run events | `iter_events` | source; local tests |
| Cancellation | `cancel_run` | live: the platform recorded it |
| Human approval and redrive | not implemented | source |
| Usage and cost | `UsageView` | live: tokens reported, cost unknown and kept as unknown |
| Webhook signature | `sign_payload`, `verify_signature` | the platform's own signer gives the same value as our test constant |
| Webhook delivery | `/api/v1/brain/webhook` | not exercised: the throwaway platform sets no webhook URL |
| Run budget | not sent | source: accepted and **ignored** (platform story US-934) |
| Per-run deletion | none possible | source: only `agent.text` events and finished webhook deliveries are pruned |

## What this means

- The contract AIROS uses is right for the resume slice.
- Do not rely on a platform budget to cap spending. It has no effect today.
- Run inputs and outputs stay on the platform. This still blocks personal data
  in production (ADR 0010, 0013).

## Re-check

```bash
cd backend
.venv/Scripts/python -W ignore -m scripts.live_resume_check --platform-repo ../../central-brain-agent-platform
```
