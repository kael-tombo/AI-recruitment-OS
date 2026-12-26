# ADR 0018 — A transcript needs the candidate's own yes, and a quote must be in it

- Status: Accepted
- Date: 2026-12-26
- Related: 0009, 0013, 0014, 0015

## Context

An interviewer's memory is weak evidence. A transcript is better, but it holds what a
person said, and a recruiter who ticks "the candidate agreed" proves nothing.

## Decision

1. The candidate answers for themselves, with a one-time link and without an account.
   AIROS stores a hash of the code, the date and the version of the wording they read.
2. No text can be saved before a yes. A no is final for the workspace until the
   candidate changes it or is asked again. The screen says that it must not count
   against them.
3. The link of someone who agreed never expires. They can read the transcript with it
   and withdraw. That deletes the text and every quote taken from it.
4. A quote is saved only if its words are in the transcript. Case, line breaks and kinds
   of quotation marks do not count. A person picks the quote, names the criterion and
   says what it shows, under their name.
5. A recorded decision keeps the note but never the quote, so that a withdrawal is
   complete. The link says that notes in people's own words stay.
6. AIROS records no sound and turns no speech into text. A person adds the text. That
   needs a speech service, which costs money and receives voices: the owner decides.
7. No model reads a transcript. A summary by AI would go to CENTRAL-BRAIN, which cannot
   delete it (ADR 0013).

## Consequences

- Whoever holds the link can answer. AIROS cannot prove that it was the candidate.
- A note can repeat the candidate's words. No check finds that.
- Copies that the employer keeps elsewhere are out of reach. The page says so.
- If the candidate loses the link, only the employer can delete the transcript.
- There is no time limit on a transcript (see `PRIVACY_REVIEW.md`).
