# 31 · Tenant and mail migration

Transform an exported mailbox into an importable mbox archive. Apply a tenant address map, deduplicate stable message IDs and reconcile against a destination inventory.

[![Message export and Account mapping feed Map and deduplicate. Output and review paths show Text mail archive and Unmapped address.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 31` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Verify message counts and archive integrity. Attachments and calendars are out of scope.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 31 --out report-31
python portfolio.py 31 --exception --out review-31
python portfolio.py 31 --input projects/31-mail-migration/sample.json
```

Each new output directory contains `report.html` and `result.json`. Additional files for one or both runs include `mail.mbox`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use unique local IDs and simple email addresses. Map both internal senders and recipients. An unmapped message blocks the entire export. Verify message counts in a scratch mail reader before importing. Keep the original export for rollback. This format covers text mail only, excluding calendars, attachments and delegated access.

| Field | Type | Example or record fields |
|---|---|---|
| `accounts` | Array | source, target |
| `messages` | Array | id, sender, recipient, subject, text |
| `existing` | Array | Values |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "migrated": [
    "m2"
  ],
  "already_present": 1,
  "unmapped": []
}
```

**Exception result** · `review` after changing `accounts` in the sample.

```json
[
  "m2"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_31`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
