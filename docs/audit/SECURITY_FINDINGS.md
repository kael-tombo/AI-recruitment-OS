# Security findings

Date: 2026-12-15. Branch `airos/phase0-baseline-failclosed`.

Severity is about effect on a real deployment, not on a demo.

| ID | Finding | Severity | Status |
| --- | --- | --- | --- |
| SEC-01 | About 200 API routes had no authentication dependency | Critical | Fixed: default-deny boundary, `test_default_deny.py` |
| SEC-02 | Services trusted `X-Tenant-ID` and `X-User-ID` from the caller | Critical | Fixed: the boundary replaces both from the token |
| SEC-03 | Candidate code ran in a subprocess on the API host | Critical | Contained: executor off by default, refused in production |
| SEC-04 | Assessment results were invented from code shape | Critical | Fixed: 503, no score (`test_ppe_execute_returns_503_not_a_score`) |
| SEC-05 | PPE sessions were process-wide and not tenant scoped | High | Fixed: table + owner/tenant check, cross-tenant 404 |
| SEC-06 | Mock LLM output could reach production | High | Fixed: `resolve_allow_mock`, `LLMUnavailable` |
| SEC-07 | Legacy `/auth/sso/{provider}` issued placeholder tokens | High | Fixed: 501 |
| SEC-08 | Demo seeding could run in production | High | Fixed: `DEMO_ENABLED=false`, admin only, 404 in production |
| SEC-09 | 48 endpoints returned invented data as if measured | Medium | Fixed: 501 `capability_withheld` |
| SEC-10 | Workflow trigger wrote a run with every step `completed` | Medium | Fixed: 501, no run written |
| SEC-11 | Billing runs in mock mode with no live provider | Medium | Open: labelled in the registry |
| SEC-12 | Many services keep data in process memory | Medium | Open: see `DATA_PERSISTENCE_AUDIT.md` |
| SEC-13 | Duplicate service trees (`coding-assessment` / `coding_assessment`) | Low | Open |
| SEC-14 | `dashboard/dev/*`, `/dev/*` and `/graphql/playground` were routable | Low | Fixed: 404 in a production build, checked in a browser run |
| SEC-15 | Candidate data may reach a platform that cannot delete a run | High | Contained: production refuses until ADR 0013 is closed |
| SEC-16 | Anyone could register as `super_admin` by putting the role in the sign-up request | Critical | Fixed: sign-up creates candidates only, `test_registration_boundary.py` |
| SEC-17 | Every self-registered or SSO account joined the shared tenant `default`, and that tenant id could read and change all tenants | Critical | Fixed: a private tenant per person; only `super_admin` crosses tenants. **Existing accounts are not migrated** |
| SEC-18 | One closed dashboard WebSocket put the API in an endless loop and stopped every request | Critical | Fixed: `test_websocket_boundary.py` |
| SEC-19 | The socket relay `/api/v1/ws/ws/{id}` passed messages between users of different tenants | High | Fixed: operator only. The HTTP broadcast routes were already closed at the boundary; the router now checks too |
| SEC-20 | The service worker and `Cache-Control` let browsers keep private API answers | High | Fixed: `private, no-cache`, `no-store` for resumes, caching worker removed |
| SEC-21 | A caller could switch off the password rules with a request field | Medium | Fixed: field removed |
| SEC-22 | The candidate page showed the signed-in user's own resumes as the candidate's | Medium | Fixed: says that no resume was shared |
| SEC-23 | The dashboard WebSocket sends the access token in the URL, where proxies and logs can keep it | Medium | Fixed: the token is the first message, and a token in the URL is ignored (`test_realtime.py`, `workspace.spec.ts`) |
| SEC-24 | A new account is active before its email is verified | Medium | Open |
| SEC-25 | A customer's own admin could grant billing credit and refunds, and older billing routes shared one account between customers | High | Fixed: operator only; older routes 501 |
| SEC-26 | A damaged resume upload deleted the stored resume | High | Fixed: the file is read first, 422 if unreadable |
| SEC-27 | One request blocked the whole API while the queue's broker was down; each GraphQL request kept a database connection | High | Fixed: 5 s limit then 503; the session is closed after each request |
| SEC-28 | The refresh token is kept in localStorage, where an injected script could read it | Medium | Open: use an httpOnly cookie |
| SEC-29 | Any signed-in user could get an access token for any user id they knew, by joining a collaboration room. The account routes look a user up by id only, so this reached other tenants | Critical | Fixed: rooms withheld (501), code removed, `test_websocket_boundary.py`. Tokens issued before the fix end after 30 minutes. API keys are not covered: check them if this code was ever deployed |
| SEC-30 | A customer's own admin could move the workspace to any plan, which lifts its limits, or suspend it. The plan was kept in memory, so a restart put every customer back on the free plan | High | Fixed: `tenants` table, plan and status operator only (`test_tenant_management.py`) |
| SEC-31 | Interviewer availability was one list for all customers: any signed-in user could read and replace it by id | Medium | Fixed: withheld (501) |
| SEC-32 | Suspending a workspace changed a label only: its people kept full access | Medium | Fixed: refused at the boundary on the next request, at sign-in, renewal and on new sockets (`test_suspended_workspace.py`) |

## What was not tested

- No penetration test, no dependency scan in this session, no load test.
- The default-deny list was reviewed by reading it, not by probing a live
  deployment.
- Backup and restore were not exercised.
