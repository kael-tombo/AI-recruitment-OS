# Frontend and backend alignment

Method: read the route list in `backend/main.py` (62 mounts), the page list in
`frontend/src/app` (79 pages) and the API client in
`frontend/src/services/api/client.ts`. No screen was opened.

## Public pages

| Page | Backend | State |
| --- | --- | --- |
| `/` | none | static, truthful copy |
| `/jobs`, `/jobs/[id]`, `/jobs/saved` | `/api/v1/jobs` | implemented |
| `/jobs/[id]/apply` | `/api/v1/jobs/.../apply` | implemented |
| `/pricing` | `/api/v1/billing/plans` | implemented, mock payments |
| `/contact` | `/api/v1/support/tickets` | implemented |
| `/login`, `/register` | `/api/v1/auth` | implemented |
| `/about` | none | mentioned in footer; content not audited for claims |

## Workspace pages

The dashboard has about 60 pages. They were grouped by the answer the backend
now gives:

- **Real data**: candidates, jobs, applications, interviews, notifications,
  resumes, team, workflows (list and edit).
- **Unavailable (501)**: analytics, AI performance, AI copilot, AI evaluation,
  fraud, compliance automation, reports, exports, workflow trigger.
- **Partial**: assessments (session works, execution does not), interviews
  (schedule and notes work, AI summaries do not).

## The problem this exposes

A page that calls a withheld endpoint shows an error, not an explanation. The
user cannot tell "not built" from "broken". Each such screen needs the
`capability_withheld` code mapped to a short message and a link to the registry.

## Not checked

- Which pages are reachable from navigation.
- Whether any page still shows placeholder numbers of its own.
- Mobile layout, contrast or keyboard order.
