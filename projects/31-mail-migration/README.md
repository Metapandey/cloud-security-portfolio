# 31 · Tenant and mail migration

Transform an exported mailbox into an importable mbox archive. Apply a tenant address map, deduplicate stable message IDs and reconcile against a destination inventory.

```mermaid
flowchart LR
    A["Source mail"] --> B["Address mapping"] --> C["Verified archive"]
```

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 31 --out report-31
python portfolio.py 31 --exception --out review-31
python portfolio.py 31 --input projects/31-mail-migration/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `mail.mbox`. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Use unique local IDs and simple email addresses. Map both internal senders and recipients. An unmapped message blocks the entire export. Verify message counts in a scratch mail reader before importing. Keep the original export for rollback. This format covers text mail only, excluding calendars, attachments and delegated access.

| Field | Type | Example or record fields |
|---|---|---|
| `accounts` | Array | source, target |
| `messages` | Array | id, sender, recipient, subject, text |
| `existing` | Array | Values |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "migrated": [
    "m2"
  ],
  "already_present": 1,
  "unmapped": []
}
```

Change `accounts` as shown in the exception file. Expect `review` with these findings.

```json
[
  "m2"
]
```

Run `python -m unittest discover -s tests_local -k test_31` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
