# ADR 0002 — Assessment sessions are tenant- and owner-scoped

- Status: Accepted
- Date: 2026-12-13

## Context

PPE sessions lived in a module-level dictionary keyed only by session id. Any
authenticated user from any tenant could read, submit to, or take hints from
another tenant's session. The session also used an id format that made
enumeration guesses cheap.

## Decision

- A session records `tenant_id` and `user_id`.
- Access is checked by `shared/assessments/access.py`:
  - wrong tenant → denied, mapped to **404** with a generic message (no id echo);
  - same tenant, different owner → **403**;
  - missing session → denied.
- Tenant staff review is a separate explicit permission, not implied by tenancy.

## Consequences

- The in-memory store is still not durable. ASSESS-002 tracks the database
  replacement; the access rule carries over unchanged.
