# AIROS Threat Model (initial)

Scope: the current API + Next.js app + assessment path. Legal review is still
required; nothing here is a compliance certification.

| Threat | Impact | Current control | Gap |
| --- | --- | --- | --- |
| Cross-tenant data read (API, cache, vector, WebSocket, export) | Critical | JWT `tenant_id` claims; some route-level checks | No PostgreSQL RLS; coverage uneven |
| Execution of untrusted candidate code | Critical | Execution disabled by default | No isolated runner exists |
| Authentication bypass | Critical | Removed placeholder SSO tokens | Legacy duplicate routers may still contain bypasses |
| Prompt injection via CV, web page, transcript | High | None | No allowlisted tool policy; model inputs are unclassified |
| Model data egress | High | Provider keys required | No per-tenant retention contract or redaction |
| Malicious upload / CV malware | High | Parser exists | Type sniffing, AV scan and size caps unverified |
| Fake AI output in production | High | Mock gate defaults off | Third-party services may still fall back silently |
| Demo data in production | High | `DEMO_ENABLED=false` + production check | Billing seed path depends on same flag |
| Privilege escalation via admin routes | High | `require_admin` dependency | Admin route coverage not audited |
| PII in logs | Medium | Structured logging | Not verified for raw payload logging |
| Fabricated public claims | Medium (trust/legal) | Landing page rewritten | Other public pages not audited |
| A share code reaches someone it was not meant for | Medium | Code stored as a hash, an end date, employer account needed, every opening shown to the owner, revocable at once | The recipient is a note, not checked. A reader can copy what they saw |
| A decision link reaches the wrong person | High | Code stored as a hash and kept out of addresses, an end date, tries limited per network address, closed at once by the employer | Whoever has the link reads the page. Free text can name another person |
| An AI interview guide asks an unlawful question | High (legal) | Word rules warn, a named person approves, warnings accepted are in the audit log | Word rules miss things and cover English and French only |

## Invariants to enforce

1. Every query that returns tenant data filters by tenant **and** purpose.
2. A request never gains a tenant from a header alone.
3. Untrusted content never becomes an instruction.
4. A model never produces a final adverse decision.
5. No result is shown unless a real execution produced it.
6. Candidate-private data is not visible to employers without a share grant.
7. Production cannot enable mock providers or host code execution.
