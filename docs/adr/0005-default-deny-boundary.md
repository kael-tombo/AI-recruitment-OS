# ADR 0005 — Default-deny authentication boundary for the API

- Status: Accepted
- Date: 2026-12-14

## Context

About 200 routes had no authentication dependency. Each route opted in by hand,
so a forgotten dependency exposed data. Several services also trusted
`X-Tenant-ID` and `X-User-ID` headers sent by the caller, which allowed one
tenant to name another.

## Decision

- `shared/middleware/default_deny.py` runs before routing. A request without a
  valid token gets `401` unless it matches a short reviewed list of public
  routes, each with a written reason.
- The middleware replaces `X-Tenant-ID` and `X-User-ID` with the values in the
  verified token. A caller cannot set them.
- Operator-only stores (mailing, background jobs, WebSocket broadcast) require
  the operator role.
- Per-route role and ownership checks still apply. The boundary does not replace
  them.

## Consequences

- A new route is private until someone adds it to the list with a reason.
- Tests assert that the public list is reviewed: `test_default_deny.py` fails if
  an unreviewed route answers without a token.
