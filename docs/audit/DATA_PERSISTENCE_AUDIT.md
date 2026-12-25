# Data persistence audit

Question: does a record survive a restart, and can two workers see it?

Method: search for module-level dict stores in `backend/apps/*/main.py` on
2026-12-14, then check which routes still write to them.

## Durable now

| Record | Table | Migration |
| --- | --- | --- |
| Resume document, text, claims | `resume_documents`, `resume_claims` | 0003 |
| Resume extraction state | `resume_extractions` | 0003 |
| Platform webhook receipts, erasure obligations | `brain_webhook_receipts`, `brain_erasure_obligations` | 0003 |
| Assessment session, hint and submission counts | `assessment_sessions` | 0004 |
| Workspaces (name, plan, status), support tickets and messages | `tenants`, `support_tickets`, `support_messages` | 0007 |
| Users, candidates, jobs, applications, interviews, workflows, notifications | existing tables | baseline |

## Still in process memory (found, not yet fixed)

`activity_service`, `ai_evaluation_service` (`_evaluations`, `_feedback`),
`ai_orchestrator` (`TASKS_DB`), `batch_service`,
`compliance_automation_service`, `export_service`, `fraud_detection_service`,
`resume_analysis_service`, `search_service` (counters),
`sso_service` (`LINKED_ACCOUNTS_DB`, `TOKENS_DB`, `USERS_DB`),
`user_service`, `webhooks_service`,
`workflow_automation_service`.

Most of these services now answer 501 for the affected routes, so the missing
durability does not currently produce a false result. It still blocks any real
implementation: a restart loses the state.

## Consequences

- None of these stores may be treated as the record of truth.
- Moving one to a table follows the assessment-session pattern: model, table,
  migration with a downgrade, route reads and writes, restart test.
