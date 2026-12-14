# ADR 0006 — Withhold a capability instead of inventing its result

- Status: Accepted
- Date: 2026-12-14

## Context

Several endpoints answered with invented data: scores derived from the
characters of a candidate id, fixed "AI" analyses, random metrics, heuristic
"test results". A client could not tell such an answer from a real one.

## Decision

- `shared/core/withheld.py` raises `501` with
  `{"code": "capability_withheld", "capability": ..., "message": ...}`.
- 48 endpoints across the services now return this response. The route stays in
  the OpenAPI description so a client can tell "not built" from "failed".
- Endpoints that wrote a false success are included. `POST /workflows/{id}/trigger`
  used to save a run with every step marked `completed` without running a step.
  It now returns `501` and writes nothing.
- There is no setting that restores the old behaviour.

## Consequences

- Some screens and demo paths show an error state. This is the true state.
- A capability returns to service only with a real implementation and a test
  that proves its output comes from that implementation.
