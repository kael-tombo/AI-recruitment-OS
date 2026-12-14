# ADR 0003 — Public claims must be provable

- Status: Accepted
- Date: 2026-12-13

## Context

The public landing page displayed invented customer logos, testimonials with
metrics, and statistics (125,000 candidates, 520 companies, 95% matching
accuracy). Page metadata emitted a fabricated aggregate rating. None of these
had a source.

## Decision

1. Public pages show only claims that link to real evidence, or that are clearly
   labelled as conceptual previews.
2. Product status comes from a single registry
   (`frontend/src/lib/availability.ts`, mirrored in
   `docs/engineering/FEATURE_REGISTRY.md`). Only `verified` and `pilot` may be
   advertised as available.
3. No testimonials, logos or outcome metrics until a customer has approved
   publication and the source is recorded.
4. Blocked capabilities show the blocker, not a dead end.

## Consequences

- The landing page is less promotional. This is deliberate.
- Each product page must read the registry instead of hard-coding claims.
