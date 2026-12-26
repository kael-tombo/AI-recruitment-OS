# Feature inventory

Status words follow `docs/engineering/FEATURE_REGISTRY.md`:
implemented, verified, pilot, planned, blocked, deprecated.

| Area | What exists in code | Status |
| --- | --- | --- |
| Identity | register, login, refresh, logout, MFA, API keys | implemented (E2E flow passes) |
| Tenants and users | tables, admin routes | implemented |
| Candidates | CRUD, import, timeline, tags, pools | implemented |
| Jobs and applications | CRUD, pipeline stages, public job board | implemented |
| Interviews | scheduling, notes, completion | implemented |
| Notifications | in-app feed, admin create, preferences | implemented |
| Workflows | CRUD, activation | implemented; trigger blocked |
| Assessments (PPE) | problems, sessions, hints | implemented; execution blocked |
| Coding assessment | problems, submissions | implemented; execution blocked |
| Resume intelligence | upload, extract, review, delete | implemented; real run pending |
| Brain gateway | client, webhooks, config | implemented; unchecked against source |
| Analytics | legacy endpoints | blocked (withheld) |
| AI orchestration | agent list | blocked (withheld) |
| AI evaluation, fraud, export, compliance automation | CRUD shells | blocked (withheld) |
| Billing | plans, subscriptions, mock Stripe | implemented, mock only |
| SSO | provider list, OAuth start | mock only |
| Career workspace | candidate-owned profile and CRM | planned |
| Passport, Learn, Workforce, Market, Mobility | — | planned |

## Note on breadth

The repository has more module names than working modules. This inventory is
deliberately shorter than the router list. That is the finding.
