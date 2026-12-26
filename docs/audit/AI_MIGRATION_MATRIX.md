# AI migration matrix

Date: 2026-12-15. Every place where AIROS calls a model, found by searching for
callers of `LLMRouter`, and whether the gateway mounts it.

Target: one execution path, CENTRAL-BRAIN. No new caller of `LLMRouter`.

| Capability | Code | Reachable | Behaviour today | Decision |
| --- | --- | --- | --- | --- |
| Resume claim extraction | `shared/resume_intelligence` | yes | CENTRAL-BRAIN, quote evidence | done |
| Candidate chat and job questions | `shared/ai/chat_assistant.py` | yes, no screen | legacy router; keyword matches get canned salary, benefit and process text | withhold, then rebuild on job facts |
| "Schedule interview" chat action | same | yes, no screen | answers "Interview confirmed" and **schedules nothing** | withhold first |
| Interview guide for a job | `shared/interview_guides` | yes | CENTRAL-BRAIN, rule checks, named approval | done, not run with a real model |
| Interview practice and prep guide | `shared/interview_coach` | yes, no screen | legacy router; on failure returns fixed questions without saying so | withhold, then migrate |
| Interview answer feedback | same | yes, no screen | legacy router; on failure says it was not evaluated | migrate |
| Nine recruiting agents | `apps/ai_orchestrator/agents.py` | through `/api/v1/ai` | legacy router; unavailable is reported | migrate one at a time, each with its evidence rule |
| Job description optimizer | `apps/jd_optimizer` | not mounted | legacy router | leave unmounted |
| Content generation | `apps/content_generation` | not mounted | legacy router | leave unmounted |
| Assessment question generation and grading | `shared/assessments` | not mounted | legacy router | leave unmounted; needs rubrics first |

`LLMRouter` can be removed when no mounted row uses it.
