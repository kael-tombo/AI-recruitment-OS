# ADR 0014 — AI drafts need a named approval, and sharing is a revocable grant

- Status: Accepted
- Date: 2026-12-26
- Related: 0004, 0008, 0009, 0013

## Context

Interview guides are the second kind of AI work. Copying the resume service would
have copied its crash and retry rules. Sharing is the first path on which an
employer reads data that belongs to a candidate.

## Decision

1. `shared/brain/tasks.py` drives every AI task. A new kind supplies its input, its
   output check and its workflow, and is listed in `shared/brain/kinds.py`.
2. The platform receives the job only, with contact details removed. The production
   gate of ADR 0013 also covers guides, although a job is not personal data by
   nature: a description can name a person. Loosening it is the owner's decision.
3. A draft is used by nobody until a person approves it. The approval carries the
   questions on that person's screen. An approved guide never changes.
4. Word rules warn about protected topics and missing criteria. They miss things and
   raise false alarms, so a person can accept a warning, and the audit log counts it.
5. A share points at claims, not at copies. Rejecting or deleting a claim removes it
   for the reader. Only confirmed claims can be shared.
6. A share opens for a signed-in member of an employer workspace who has the code.
   AIROS stores a hash of the code, and shows the owner who opened it.
7. No screen calls a shared claim verified.

## Consequences

- The recipient is a note of the owner. Someone who gets the link from the recipient
  can open it too. The owner sees their name and can stop it.
- What a reader wrote down or photographed cannot be taken back.
- Erasing an account erases its resumes, claims and shares.
