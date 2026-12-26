# Vision: evidence about work, owned by the person

Date: 2026-12-26. Status: proposed by the implementation agent, for the owner to
accept or change. This page says where AIROS could go. It is not a promise and not
marketing copy. What exists today is in `/feature-registry.yaml`.

## From a hiring tool to a shared record of work

AIROS started as recruitment software: jobs, candidates, a pipeline. The wider
idea is that hiring, learning and internal moves ask the same question: **what
can this person show they can do, and what does this work need?** Today each
company asks it again from zero, and the person never keeps the answer.

AIROS can hold that answer once, with its evidence, under the person's control.

## The loop

| Step | Question | Product | Today |
| --- | --- | --- | --- |
| 1. Describe | What does this work need? | Hire | Criteria for each job, in development |
| 2. Claim | What do I say I can do? | Career | Resume claims with quotes, in development |
| 3. Share | Who may see it, and until when? | Passport | Codes with an end date, in development |
| 4. Observe | What was shown, in the same way for everyone? | Interview, Assess | Approved guides, in development. Work samples are blocked by the runner |
| 5. Decide | Who decided, on which evidence, and why? | Hire, Trust | Decision record, in development |
| 6. Return | What does the person learn and keep? | Hire, Passport | They read the decision and answer, in development. Keeping an observation is not built |
| 7. Grow | What is missing for the next role? | Learn, Workforce | Not built |

Steps 1 to 5 now connect, and step 6 has started. Steps 6 and 7 make it more than hiring software: the
evidence goes back to the person, and becomes the start of the next step.

## What AI does, and what it does not

- It turns unstructured text into drafts: claims with quotes, questions for criteria.
- A fixed rule checks each draft. A named person accepts it.
- It never scores, ranks or rejects a person, and it never decides.
- Every AI task runs through one path (`shared/brain/tasks.py`): versioned,
  resumable, cancellable, with its token use on record.

## Next, in order

Each horizon starts only when the one before it is proven with real people.

### Horizon 1: prove the loop with one employer
- Migrate real criteria, one job, about ten applicants who agreed to take part.
- Measure: reviewer agreement, time for each application, share of criteria with
  evidence, share of AI questions kept unchanged.
- Needed first: deletion in CENTRAL-BRAIN (ADR 0013), an invitation for the first
  admin of an employer (backlog 19), answers to the open
  gaps of the privacy review (`docs/engineering/PRIVACY_REVIEW.md`).

### Horizon 2: give the evidence back
- A candidate sees the decision, its reason and the evidence, and can answer (HIRE-005): built, not tested with people.
- With both sides' agreement, an observation from an interview becomes an entry in
  the person's Passport, naming who observed it.
- Interview practice on the candidate's side, from public criteria only.

### Horizon 3: from hiring to growing
- Compare a person's own evidence with a role and list the gaps. No score.
- Learning plans that end in a work sample, not in a certificate of attendance.
- The same view inside a company, owned by the employee (PP-013).

### Horizon 4: an open layer
- Portable, signed credentials (W3C VC) that work without AIROS.
- A partner API with scoped consent, so other tools can read a share.
- Market signals only from licensed sources, with a date and an uncertainty.

## What would prove this wrong

- Reviewers do not agree more with evidence and guides than without them.
- Candidates do not share, or employers do not open what is shared.
- AI drafts take longer to correct than to write by hand.

Any of these stops the next horizon. They are measured in horizon 1.

## What AIROS will not become

A universal score for people, a ranking bought by employers, a prediction of who
will resign, or a system in which nobody can say who decided.
