# Resume intelligence slice

Status: implemented and tested against an in-process stand-in only. No real
CENTRAL-BRAIN run has been made yet (RESUME-004).

## Flow

1. `POST /api/v1/resumes/upload` checks the type and size, extracts text
   deterministically (PDF via PyMuPDF, DOCX via python-docx), refuses a scanned
   file or a suspected zip bomb, and stores the document. A repeat upload of the
   same bytes returns the existing document.
2. `POST /api/v1/resumes/{id}/extractions` needs an extracted text and a
   consent flag. It locks the document row, writes a `queued` extraction, then
   submits a run to CENTRAL-BRAIN with the extraction id as the idempotency key.
3. The platform replies with a run. The service stores `running` and then polls
   or waits for the signed webhook at `/api/v1/brain/webhook`.
4. The reply is validated against the workflow schema. Each claim must quote the
   resume. A claim without a matching quote is dropped.
5. The candidate reads the claims on `GET /api/v1/resumes/{id}` and can delete
   the document, which erases every derived row. An erasure obligation is
   recorded when the remote copy cannot be confirmed gone.
6. A reconciler advances rows that a restart or a lost event left behind.

## Where the data goes

Resume text leaves AIROS only after contacts are redacted. In production the
call is refused until the platform can delete a single run (ADR 0013).

## How to test

```bash
cd backend
.venv/Scripts/python -m pytest tests/test_resume_evidence.py tests/test_resume_slice.py \
  tests/test_brain_client.py -q -p no:cacheprovider
```

Set `TEST_POSTGRES_URL` to run the same slice tests with real row locks and
constraints against a disposable, migrated database.

Not tested here: a real model, a real platform outage, a real delayed webhook.
The stand-in covers AIROS' own state machine only.
