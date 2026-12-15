# User stories

The format the repository uses. Only the stories below exist. A planned story
is not a promise.

---

```yaml
id: AIROS-S001
title: Candidate uploads a resume and reviews extracted claims
pain_points: [PP-003, PP-002]
stakeholder: Candidate
business_objective: Professional claims exist with a quote the owner can check
problem_statement: A resume is a claim; nobody can see which part of it supports a skill

scope:
  included:
    - upload PDF or DOCX with text
    - deterministic text extraction
    - claim extraction through a named workflow with quote evidence
    - owner review and deletion
  excluded:
    - skill normalization to external taxonomies
    - sharing with an employer

dependencies:
  - a CENTRAL-BRAIN project with a permitted model

security_requirements:
  - tenant and owner scoped access, 404 for another tenant
  - prompt injection treated as data
  - contacts redacted before the platform call

privacy_requirements:
  - consent recorded before submission
  - deletion erases every derived row
  - no production personal-data run until cross-system deletion exists

acceptance_criteria:
  - a claim without a supporting quote is marked unsupported
  - a scan is refused with a reason
  - duplicate upload returns the same document
  - cancel and reconciliation leave a truthful state

definition_of_done:
  - code, migration, tests, docs
  - one real run id recorded in worklog.md

test_strategy:
  unit: [evidence check, redaction, document validation]
  integration: [route flow with a stand-in platform, restart, deletion]
  e2e: [real model run]
  security: [cross-tenant, invalid signature, replay]

metrics:
  - share of returned claims with a verified quote
  - reviewer agreement on a sample of 50 claims

implementation_evidence:
  - backend/tests/test_resume_slice.py (128 passing set, batch 4)
  - backend/scripts/live_resume_check.py, run run_aa0e6647006d482e814053346cb54f45
  - browser run of /dashboard/my-resume against a real model (worklog, batch 7)
  - open: review by real people, reviewer agreement on 50 claims

status: implemented
```

---

```yaml
id: AIROS-S002
title: Assessment session survives a restart and is private to its owner
pain_points: [PP-006, PP-016]
stakeholder: Candidate, hiring manager
business_objective: A session can be resumed, and no other tenant can see it
problem_statement: Sessions lived in process memory and were reachable across tenants

scope:
  included: [durable table, owner and tenant checks, hint and submission counts]
  excluded: [code execution, scoring]

acceptance_criteria:
  - a new process on the same database reads the session and its hint count
  - another tenant receives 404 without the id
  - execution answers 503 and stores no result

test_strategy:
  integration: [test_ppe_session_survives_a_restart, cross-tenant 404]

implementation_evidence:
  - backend/tests/test_fail_closed_guards.py
  - migration 0004_assessment_sessions

status: verified
```

---

```yaml
id: AIROS-S003
title: A withheld capability says so instead of showing a number
pain_points: [PP-016, PP-003]
stakeholder: Recruiter
business_objective: A user can tell "not built" from "broken"
problem_statement: Screens turned a failed call into zeroes

scope:
  included: [API error carries code and capability, shared unavailable component, analytics page]
  excluded: [the other ~20 screens that still need the same treatment]

acceptance_criteria:
  - a 501 with capability_withheld shows a message and a link to availability
  - a rejected call never renders as 0

status: in progress
```

---

```yaml
id: AIROS-S004
title: Assessment execution returns a real deterministic result
pain_points: [PP-006]
stakeholder: Candidate, engineering manager
business_objective: A result comes from running tests in isolation
problem_statement: No isolated runner exists, so no result can be trusted

dependencies:
  - an isolated execution service, approved by the owner

acceptance_criteria:
  - tests run in an ephemeral container with no network and a deadline
  - the result records test ids, the runner image and the rubric version
  - a human can see the artefact and disagree

status: blocked
```

---

```yaml
id: AIROS-S005
title: A stranger who signs up can reach only their own data
pain_points: [PP-016]
stakeholder: Candidate, every tenant
business_objective: Opening sign-up does not open other people's data
problem_statement: The sign-up request chose the role, and all new accounts shared one tenant

scope:
  included: [role fixed to candidate, private tenant per person, same rule for SSO, operator-only tenant and broadcast routes]
  excluded: [migration of existing accounts, employer invitations, email verification before activation]

acceptance_criteria:
  - asking for any other role answers 403 and creates no account
  - two new accounts never share a tenant
  - a tenant admin of `default` cannot list other tenants

implementation_evidence:
  - backend/tests/test_registration_boundary.py
  - backend/tests/test_websocket_boundary.py

status: verified
```
