# Audit

What this folder is: what the code does now, and what is missing, with the
evidence for each statement.

Rules:

- A statement needs a file, a command or a test as evidence.
- "Not inspected" is written down. It is not the same as "not implemented".
- Findings are dated. A fixed finding keeps its entry and gains a fix note.

| File | Question it answers |
| --- | --- |
| `CURRENT_STATE.md` | What is this repository, right now? |
| `FEATURE_INVENTORY.md` | Which capabilities exist, and in what state? |
| `ARCHITECTURAL_DEBT.md` | What will slow the next change down? |
| `SECURITY_FINDINGS.md` | What can an attacker do now? |
| `AI_INTEGRITY_AUDIT.md` | Which answers came from a model and which were invented? |
| `DATA_PERSISTENCE_AUDIT.md` | What survives a restart? |
| `CENTRAL_BRAIN_CAPABILITY_MATRIX.md` | What does the platform actually offer? |
| `FRONTEND_BACKEND_ALIGNMENT.md` | Which screens call which routes? |
| `MIGRATION_MATRIX.md` | How do old pieces move to the target architecture? |
| `PRODUCTION_READINESS.md` | Which quality gates pass? |

The verified baseline also lives in `docs/engineering/CURRENT_STATE_AUDIT.md`
and `docs/engineering/FEATURE_REGISTRY.md`. The registry is the status source.

## Limits of this audit

- The CENTRAL-BRAIN repository is not on this machine. Its section is based on
  the mission text only, not on its source.
- The full pytest suite was not run: the repository pins Python 3.12 and this
  machine has 3.14 (blocker B-001).
- No screen was viewed in a browser. Frontend state is from the code and the
  build output.
