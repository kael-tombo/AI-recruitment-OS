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
| Interview coaching | Template advice presented as analysis | review pending | 501 where withheld |

## The one real AI path

`shared/resume_intelligence/` registers a versioned agent and workflow with
CENTRAL-BRAIN, submits a run and validates the reply against a JSON schema.
Each claim must quote the resume. A claim without a quote is dropped.

Status: tested against an in-process stand-in only. No real model has run
(RESUME-004). Therefore G3 is **not** met for the resume path yet: the code is
honest, but "real inference works" is unproven.

## Remaining risk

- The contract in `shared/brain/contracts.py` was written from the mission text.
  It was not checked against the platform source, which is not on this machine.
- Client-side AI features in the dashboard may still call old endpoints. They
  now receive 501. This is correct but unvisited in a browser.
