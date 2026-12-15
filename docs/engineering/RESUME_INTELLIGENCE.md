# Resume intelligence slice

Status: works end to end in development, with one synthetic resume. Real run:
`run_aa0e6647006d482e814053346cb54f45`, 2026-12-15. It took 15.5 s on the free model
`opencode-go/muse-ember-1.1-free`, because the first model on the route had no
quota left. 1954 tokens in, 1546 out, cost not reported. All 9 expected facts
were found, all 10 claims had a quote, and the instruction hidden in the resume
was not followed. One sample says the path works. It does not measure accuracy.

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
   resume. A claim whose quote is not in the text is kept and marked
   `unsupported`, so the owner sees what the model got wrong.
5. The candidate reviews the claims on `/dashboard/my-resume`: confirm, correct
   or reject each one next to its quote. The candidate can also delete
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

For a real model run, use `scripts/live_resume_check.py` (see
`docs/audit/CENTRAL_BRAIN_CAPABILITY_MATRIX.md`).

Not tested: a real platform outage, a real webhook delivery, a real person's
resume, and any language other than the one synthetic sample.
