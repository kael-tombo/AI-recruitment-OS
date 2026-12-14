# ADR 0009 — AIROS owns professional knowledge and evidence

- Status: Accepted
- Date: 2026-12-14
- Related: 0004, 0010

## Context

An AI result is not evidence. A candidate claim, an extracted claim, an
assessment result and a verified credential have different weight. If the
platform keeps the only copy, a candidate cannot correct it and AIROS cannot
prove where a claim came from.

## Decision

1. AIROS stores professional records: documents, claims, quote evidence,
   assessments, credentials and their provenance. The platform receives only
   the context a named workflow needs, with contacts removed where possible.
2. Every professional claim records where it came from and which class it is:
   self-declared, extracted, observed, assessed, verified, missing or
   conflicting.
3. An extracted claim must quote the source document. A claim without a matching
   quote is dropped, never repaired or inferred.
4. A proposal from an agent is a proposal. A business workflow and an authorized
   person decide whether it becomes a fact or an action.
5. There is no universal employability score. AIROS reports evidence, not a
   person's worth.

## Consequences

- Business tables are not exposed to agents. Access goes through the gateway.
- The evidence graph starts in PostgreSQL with relational links. A graph
  database is added only when a measured query need exists.
