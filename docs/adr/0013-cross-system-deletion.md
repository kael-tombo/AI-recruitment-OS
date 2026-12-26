# ADR 0013 — Do not send personal data to a system that cannot delete it

- Status: Accepted
- Date: 2026-12-14

## Context

CENTRAL-BRAIN keeps run inputs, step outputs and events. As inspected, it offers
no project-level deletion endpoint for a single run or subject. A candidate who
asks for erasure could not be honoured for the copy held there.

## Decision

- In production, AI processing of personal data is refused until cross-system
  deletion exists: `CB_PERSONAL_DATA_APPROVED` defaults to `false` and
  `BrainConfig.unavailable_reason()` reports why.
- Resume text sent to the platform is redacted first: email addresses, phone
  numbers and links are removed.
- AIROS records a `BrainErasureObligation` when a remote copy cannot be confirmed
  deleted, so the gap is visible instead of assumed away.
- A deletion request erases every AIROS copy: document, text, claims,
  extractions and receipts.

## Consequences

- The resume slice runs in development and test. Production enablement waits on
  a platform deletion contract.
- The obligation table is the evidence used to close this ADR.
