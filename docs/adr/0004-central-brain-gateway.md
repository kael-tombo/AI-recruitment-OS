# ADR 0004 — AIROS calls CENTRAL-BRAIN through a typed Python gateway

- Status: Accepted
- Date: 2026-12-14

## Context

AIROS mixed model-provider calls into business services. Results could not be
audited, versioned or cancelled, and each service held its own provider config.
CENTRAL-BRAIN already owns registration, durable runs, events and budgets. AIROS
must not rebuild that engine.

## Decision

- `backend/shared/brain/` holds the only client to CENTRAL-BRAIN: `config.py`
  (settings, `unavailable_reason`), `contracts.py` (pydantic models checked
  against the platform source), `client.py` (registration, submit, poll, cancel,
  health), `signatures.py` (HMAC over timestamp and raw body), `errors.py`.
- Retries cover only safe calls: reads, immutable registration (a version is
  never re-sent) and run submission, which carries an `Idempotency-Key`.
- The client never sends tenant identifiers, user identifiers or secrets in a
  log line. `BrainConfig.__repr__` hides keys.
- `CB_ENABLED=false` means AI work is off. The services answer "unavailable";
  they never fall back to a local provider or to mock output.

## Consequences

- AIROS business state is separate from platform run state. A task can be
  `queued` in AIROS while the platform run is unknown; reconciliation resolves it.
- Personal data does not enter the platform in production until cross-system
  deletion exists (ADR 0013). `CB_PERSONAL_DATA_APPROVED` gates this.
