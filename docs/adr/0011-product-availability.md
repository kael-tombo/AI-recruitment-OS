# ADR 0011 — Product availability comes from one registry

- Status: Accepted
- Date: 2026-12-14
- Related: 0003

## Context

The public site showed customer counts, testimonials and ratings that did not
exist. A visitor could not tell a working feature from a plan.

## Decision

1. `docs/engineering/FEATURE_REGISTRY.md` is the source of truth for status:
   `implemented`, `verified`, `pilot`, `planned`, `blocked`, `deprecated`.
2. `frontend/src/lib/availability.ts` mirrors it. Both change in the same
   commit, and only `verified` or `pilot` may be described as available.
3. Public pages take their availability labels from that file. A planned item
   is labelled planned on the page that mentions it.
4. A call to action must reach something real: a working route, a form that
   stores the request, or a page that explains the state.
5. Structured data and metadata may not state a rating, a customer count or a
   partnership that AIROS cannot show.

## Consequences

- Marketing copy changes when the registry changes, not on its own.
- A feature that regresses changes its status in the same change.
