# B02 · Payment data protection

Build a minimized payment ledger. Enforce a field allowlist and reconcile accepted amounts without logging rejected content.

[![Classified rows and Handling rules feed Separate records. Output and review paths show Accepted totals and Withheld record.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py B02` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Synthetic classification does not demonstrate PCI compliance.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py B02 --out report-B02
python portfolio.py B02 --exception --out review-B02
python portfolio.py B02 --input labs/B02-payment-export/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `minimized.json`. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Synthetic tokens only. Only row positions are returned for rejections. A single rejection withholds the full file. This does not certify PCI compliance.

| Field | Type | Example or record fields |
|---|---|---|
| `rows` | Array | id, token, cents, currency, customer, memo, sensitive_auth |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "accepted": 1,
  "withheld": 0,
  "accepted_cents": 99
}
```

Change `rows` as shown in the exception file. Expect `review` with these findings.

```json
[
  1
]
```

Run `python -m unittest discover -s tests_local -k test_B02` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[PCI DSS](https://www.pcisecuritystandards.org/standards/PCI-DSS/) / [CIS Controls](https://www.cisecurity.org/controls)

**Review owner** · Payments owner

**Evidence** · Classification and sharing decision

**Escalation** · Quarantine the export, remove sensitive fields and rerun DLP.
