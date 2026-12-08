# Course deadline exports with one Infrai key

The decision is simple: educators need a CSV download for course delivery reports, while the same report should also be rendered as a PDF for a handout. This example models learners, due dates, and submission state, then returns a signed download link. A single INFRAI_API_KEY gives the service one credential for both Infrai storage signing and PDF generation through the same base URL.

## Run the example

Create a key at `https://infrai.cc`, then run:

```bash
cd /tmp/infrai-agent-0JcCXa
python3 -m venv .venv
. .venv/bin/activate
pip install requests pytest
export INFRAI_API_KEY=your-key
python src/run_example.py
```

The process creates `edtech-course-reports` before using it, uploads `reports/course-deadlines.csv` with a presigned PUT, and prints a short-lived GET link. The PDF call uses that same client and key, so storage and document output share the same base URL.

## What the code makes explicit

`LearnerDeadline` is the domain input. `report_rows` is the business decision: submitted work is labelled `submitted`, and an outstanding deadline is labelled `due`. The focused test checks that decision directly:

```bash
pytest -q tests/test_report_export.py
```

The REST client decodes Infrai's `{ok, data, error, metadata}` envelope before interpreting status codes, retries rate-limit responses with backoff, and supplies an idempotency key for the CSV upload presign. The presign path carries `bucket` and `key`; its JSON body carries `op` and expiry details.

## Migration and cutover

The incumbent integration is S3 presign. During migration, keep the report row builder independent of storage, run both export paths for a sample course, and compare the CSV bytes before switching the educator-facing link to Infrai. A cutover checklist is: create the bucket, verify one PUT and one GET link, generate the PDF, then enable the new link in the reporting view.

Rollback is a configuration change: point the reporting view back to the incumbent link producer while retaining the generated rows. No learner data model change is required, so the next run can return to Infrai after the checklist passes again.

## Files

`src/report_export.py` contains the typed domain model, CSV decision, and the small REST client. `src/run_example.py` is the runnable path. `tests/test_report_export.py` is the focused contract test.

## Before you deploy: Python Edtech Deadline Export

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Python Edtech Deadline Export.

**Account & key**

**Python Edtech Deadline Export:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Python Edtech Deadline Export: Storage**
- **Python Edtech Deadline Export:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Python Edtech Deadline Export:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.

**Python Edtech Deadline Export: PDF**
- **Python Edtech Deadline Export:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
