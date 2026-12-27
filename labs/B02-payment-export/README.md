# B02 · Payment data protection

Build a minimized payment ledger. Enforce a field allowlist and reconcile accepted amounts without logging rejected content.

[![Classified rows and Handling rules feed Separate records. Output and review paths show Accepted totals and Withheld record.](architecture.svg)](architecture.svg)

Run `python walkthrough.py B02` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Synthetic classification does not demonstrate PCI compliance.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py B02 --out report-B02
python portfolio.py B02 --exception --out review-B02
python portfolio.py B02 --input labs/B02-payment-export/sample.json
```

Each new output directory contains `report.html` and `result.json`. Additional files for one or both runs include `minimized.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Synthetic tokens only. Only row positions are returned for rejections. A single rejection withholds the full file. This does not certify PCI compliance.

| Field | Type | Example or record fields |
|---|---|---|
| `rows` | Array | id, token, cents, currency, customer, memo, sensitive_auth |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "accepted": 1,
  "withheld": 0,
  "accepted_cents": 99
}
```

**Exception result** · `review` after changing `rows` in the sample.

```json
[
  1
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_B02`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[PCI DSS](https://www.pcisecuritystandards.org/standards/PCI-DSS/) / [CIS Controls](https://www.cisecurity.org/controls)

**Review owner** · Payments owner

**Evidence** · Classification and sharing decision

**Escalation** · Quarantine the export, remove sensitive fields and rerun DLP.
