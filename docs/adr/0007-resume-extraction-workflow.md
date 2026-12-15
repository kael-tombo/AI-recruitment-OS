# ADR 0007 — Resume extraction is an ordered, idempotent workflow

- Status: Accepted
- Date: 2026-12-14

## Context

The first real intelligence slice must survive a crash, a timeout, a lost reply,
a duplicate webhook and a restart. A model reply is data, not proof: it can
invent a claim or copy a prompt injection.

## Decision

- Order: validate the document, extract text deterministically, persist the
  document, then commit the extraction intent **before** calling the platform.
  The extraction id is the idempotency key, so a resend maps to one run.
- The document row is locked while an extraction starts, so two clicks cannot
  create two runs.
- Evidence: every returned claim must echo a quote that appears in the resume
  text. Claims without a matching quote are kept but marked `unsupported`, never
  repaired (corrected 2026-12-15: this record said they were dropped). Contacts,
  dates of birth and similar identifiers are redacted before the platform call.
- The resume text is labelled as untrusted data in the agent instructions, and
  outputs are validated against a JSON schema with a bounded claim count.
- Webhooks are verified against the raw body and timestamp, then deduplicated by
  event id. A webhook is a hint: the service fetches the run and decides.
- A reconciler advances `queued` and `running` rows after a restart or a lost
  event. Nothing is marked complete without a platform reply.
- Deletion erases the document, text, claims, extraction and erasure records,
  and records an obligation when the remote copy cannot be confirmed deleted.

## Consequences

- One extra read per webhook, in exchange for not trusting the payload.
- A refused or unknown run leaves a row with a reason, never a partial result.
- Cross-system deletion is still missing on the platform side; see ADR 0013.
