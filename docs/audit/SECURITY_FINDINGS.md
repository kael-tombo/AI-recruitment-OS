# Security findings

Date: 2026-12-14. Branch `airos/phase0-baseline-failclosed`.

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
| SEC-14 | `dashboard/dev/*` and `/graphql/playground` are still routable | Low | Open (WEB-002) |
| SEC-15 | Candidate data may reach a platform that cannot delete a run | High | Contained: production refuses until ADR 0013 is closed |

## What was not tested

- No penetration test, no dependency scan in this session, no load test.
- The default-deny list was reviewed by reading it, not by probing a live
  deployment.
- Backup and restore were not exercised.
