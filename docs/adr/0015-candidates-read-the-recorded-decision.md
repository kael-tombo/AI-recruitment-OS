# ADR 0015 — A candidate reads the recorded decision, not a rewritten one

- Status: Accepted
- Date: 2026-12-26
- Related: 0003, 0014

## Context

A person rejected by an employer usually learns nothing, or gets a standard text
that does not match the internal reason. AIROS already records a reason and the
evidence for each decision.

## Decision

1. An employer can open a recorded decision for its subject. The person reads the
   reason word for word, the evidence, and the criteria without evidence. There is
   no field for a different reason.
2. The reader needs no account. A code opens the page. AIROS stores its hash, and the
   browser keeps it after the `#`, out of the page address sent to servers.
3. A reference is named but its text is not shown: its author was not asked. The
   names of the people who wrote observations are not shown. The person who decided is.
4. The candidate answers once. A named person replies once. An answer changes no
   stage; only a new recorded decision does.

## Consequences

- Opening a decision is the employer's choice, not automatic. AIROS sends no message.
- Whoever has the link can read the page. The employer can close it or replace it.
- An observation can still name its author or another person in its text. The
  employer sees what will be shown, and must read it first.
- A legal duty to explain or to review a decision is not settled by this feature.
