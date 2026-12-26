# Privacy review: resumes and candidate records

- Date: 2026-12-26. Backlog 14.
- Method: reading the code, and a test that erases a person and then searches the
  whole database. Not a legal opinion. No lawyer or data protection officer has read it.

## What is kept

| Data | Who can read it | Leaves AIROS? | Kept until |
| --- | --- | --- | --- |
| Resume file and its text (`resume_documents`) | The person who uploaded it | Text only, with email addresses, phone numbers and links removed, after consent. Refused in production (ADR 0013) | The person deletes it, or their account is erased |
| Claims and their quotes (`resume_claims`) | The person; employers they share confirmed claims with | No | Same |
| Candidate record, evidence, decisions, letters, interviews, offers, messages | The employer's workspace. The candidate reads a decision through a link | To the employer's own webhooks, if set | An employer erases it |
| Transcript of an interview, and quotes from it (backlog 12) | The employer's workspace, only after the candidate agreed. The candidate reads it through their link | No | The candidate withdraws, or an employer deletes it or erases the candidate |
| Resume file that an employer uploads | The workspace | No | Held in memory: gone at each restart |
| Audit trail | Workspace admins | No | No limit is set |

The name, the employer names and the dates in a resume are **not** removed before the
text is sent. Removing contact details does not make a resume anonymous.

## What erasure does now

| Case | Result |
| --- | --- |
| A candidate is erased, alone, in bulk, by a data request, or as a duplicate | The record and everything that points to it are deleted. `tests/test_candidate_erasure.py` fills each of these tables and finds nothing left |
| An account is erased | Resumes, claims, shares, assistant chats, API keys, assessment sessions and support tickets are deleted. A test fills every table with an owner and finds nothing left, except the employer's own work records |
| A candidate withdraws from a transcript | The text and every quote are deleted. Notes in other people's words stay, and the page says so before they agree |
| A session open on another device | Refused at its next request. An open live-update connection closes within 30 seconds |
| The audit trail | Keeps the action and its date. For an erased candidate the details go; for an erased account also the person, email, network address and browser |
| Proof | The audit trail records each erasure. A data request also leaves a row with its date, its reason and who asked. Neither names the candidate |

The export of a candidate reads the same rows as erasure, and each export lists what it
leaves out. It names a reference without quoting it and does not identify colleagues.

Found and fixed during this review:

- A data request answered "completed" after it had emptied six fields. Interviews,
  messages, evidence, decisions, the portfolio link and the resume file stayed.
- Deleting a candidate left their interviews, offers, messages, evaluations, notes and skills.
- Erasing an account left its email address in the audit trail and its personal API keys
  in the database.
- Any signed-in role could send a data request to erase or export a candidate. Now only
  an admin can. The plain delete button's route now refuses candidate accounts.

- The export held only the record and the profile. It answered "csv" or "pdf" and gave
  JSON, and ignored the choice of sections. Now only JSON is accepted.

Found and fixed on 2026-12-26, with backlog 29:

- Erasing an account left its assessment sessions and its support tickets.
- Two API routes listed policies that nobody wrote, and time limits with automatic
  deletion that did not exist. They now answer 501.

## What is still open

| Gap | Needs |
| --- | --- |
| Copies in CENTRAL-BRAIN cannot be deleted. AIROS records each one | Backlog 21, platform owner |
| Copies outside the database: backups, sent email, a webhook's receiver, a video provider | A rule for each, and a time limit for backups |
| No time limit on anything | The owner decides how long, for each kind of data |
| An account made through SSO has no password its owner knows, so it cannot be erased from the screen. No live SSO provider is configured | Before SSO is switched on |
| Names typed in free text about something else, and a colleague's name on a recorded decision | Accepted: no search can find them safely, and a decision needs its author |
| Erasing also removes the record of a decision, which an employer may need in a dispute | The owner decides, with legal advice |

A real employer should not start before the first three have an answer.
