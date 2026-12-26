# AI integrity audit

Question: when AIROS showed a result, where did it come from?

| Capability | Old behaviour | Evidence | Now |
| --- | --- | --- | --- |
| LLM completion | Mock text when no provider, unlabelled | `shared/ai/llm_router.py` history | `LLMUnavailable` unless a development flag is set; mock is tagged |
| Embeddings | Fallback vectors | same file | `LLMUnavailable` |
| Code assessment result | Score from code length and strings | `ppo_service` history | 503, no score |
| Agent orchestration | Fixed example per agent type | `ai_orchestrator` history | 501 `capability_withheld` |
| Workflow steps | Every step marked `completed` | `workflow_engine` history | 501, no run written |
| Analytics | Random and fixed metrics | `analytics_service` history | 501 `capability_withheld` |
| Resume parsing | Fixed JSON | `resume_analysis_service` history | 501 |
| AI evaluation | Invented scores and feedback | `ai_evaluation_service` history | 501 |
| Interview coaching | Template advice presented as analysis | `shared/interview_coach/engine.py` | **Open**: fixed questions are still returned when the model fails |
| Tenant usage | Fixed numbers for every tenant | `tenant_service` history | 501; the admin screens use real row counts |

## The one real AI path

`shared/resume_intelligence/` registers a versioned agent and workflow with
CENTRAL-BRAIN, submits a run and validates the reply against a JSON schema.
Each claim must quote the resume. A claim without a matching quote is marked
`unsupported`.

Status: one real run on a synthetic resume (`run_aa0e6647006d482e814053346cb54f45`, 2026-12-15). Accuracy over
many resumes has not been measured, so G3 stays partial.

## Remaining risk

- Chat and interview coaching still use the old router and can return fixed text.
  One chat action says an interview is confirmed and schedules nothing. See
  `AI_MIGRATION_MATRIX.md`. No screen calls them, but the routes are reachable.
- Only the screens named in `worklog.md` were opened in a browser.
