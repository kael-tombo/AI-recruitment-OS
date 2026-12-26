# ADR 0008 — Real AI, explicit unavailability and no false completion

- Status: Accepted
- Date: 2026-12-14
- Related: 0001, 0004, 0006

## Context

AIROS could answer with mock model output, heuristic "test results", fixed agent
examples and invented metrics. Each answer looked like a result. The same
problem appeared in workflows: a trigger wrote a run that marked every step
`completed` without running a step.

## Decision

1. A capability is either real or explicitly unavailable. Unavailable means a
   documented state (`503`, `501 capability_withheld` or a reason string), never
   a substitute result.
2. Mock model output is development-only, is tagged `"mock": true` and is
   refused in production (ADR 0001).
3. AIROS keeps its own task state. It never reports completion that the platform
   did not confirm. A lost reply leaves a row that reconciliation can finish
   (ADR 0007).
4. Failures are bounded: timeouts, at most two safe retries, idempotency keys on
   submission, and deduplicated webhooks. A caller sees the reason.
5. A step executor that does not exist is not simulated. The workflow engine
   returns `501` and writes no run.

## Consequences

- Some screens are empty or show an unavailable state. That is the true state.
- Every capability that depends on a provider must define its unavailable state
  and a test that proves the state is returned.
