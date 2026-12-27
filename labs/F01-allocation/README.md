# F01 · Azure cost allocation

Reconcile effective charges against an invoice and distribute shared costs to teams without losing fractional cents.

[![Cost export and Allocation weights feed Reconcile charges. Output and review paths show Team ledger and Invoice mismatch.](architecture.svg)](architecture.svg)

Run `python walkthrough.py F01` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Reconcile currency, credits and tax adjustments before posting costs.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py F01 --out report-F01
python portfolio.py F01 --exception --out review-F01
python portfolio.py F01 --input labs/F01-allocation/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use a single currency. Normalize effective costs into integer cents. The shared pool uses the largest remainder method, with alphabetical tie breaking. Unknown teams stay unallocated.

| Field | Type | Example or record fields |
|---|---|---|
| `charges` | Array | id, team, service, cents, currency |
| `weights` | Array | team, weight |
| `invoice` | Integer | `1901` |
| `currency` | Text | `USD` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "teams": {
    "legal": {
      "direct": 1800,
      "shared": 51,
      "total": 1851
    },
    "ops": {
      "direct": 0,
      "shared": 50,
      "total": 50
    }
  },
  "unassigned": 0,
  "services": {
    "compute": 1800,
    "network": 101
  },
  "invoice_difference": 0
}
```

**Exception result** · `review` after changing `invoice` in the sample.

```json
[
  "Reconcile invoice"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_F01`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[FinOps Framework](https://www.finops.org/framework/) / [Azure Well-Architected](https://learn.microsoft.com/en-us/azure/well-architected/)

**Review owner** · FinOps lead

**Evidence** · Allocation ledger

**Escalation** · Fix missing ownership tags and reconcile the total against billing.
