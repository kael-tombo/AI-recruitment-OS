# ADR 0012 — Incremental modular architecture, no rewrite

- Status: Accepted
- Date: 2026-12-14
- Related: 0004, 0006

## Context

The repository holds about 60 mounted routers, duplicate service packages
(`coding-assessment` and `coding_assessment`), two migration trees and many
in-memory stores. A rewrite would lose working behaviour and delay every
customer-visible improvement.

## Decision

1. Keep FastAPI, Next.js, PostgreSQL and Redis. Fix the boundary and the data
   path first, module by module.
2. One migration tree: `backend/alembic`. Migrations are additive and have a
   downgrade.
3. New work arrives as vertical slices: route, service, table, test, docs. The
   resume slice is the pattern.
4. A module that has no real implementation returns a documented unavailable
   state instead of a placeholder (ADR 0006). It is removed or rebuilt later,
   never silently kept.
5. No new infrastructure (Kubernetes, Kafka, a graph database, a message bus)
   before a measured need. The existing compose file stays the reference.
6. Duplicate trees are retired one at a time, after their callers move and a
   test covers the path.

## Consequences

- The repository stays runnable after each batch.
- Debt is visible in the audit and the feature registry, not hidden by new code.
