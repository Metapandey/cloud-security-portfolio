# 56 · Cost and unused resource scanner

Reconcile exported disk and public IP inventories with protection flags. Produce an owner-level opportunity ledger for idle resources.

[![Resource inventory and Retention rules feed Exclude protected items. Output and review paths show Owner cost estimate and Cleanup candidate.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 56` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Confirm dependencies and backup ownership before deleting any asset.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 56 --out report-56
python portfolio.py 56 --exception --out review-56
python portfolio.py 56 --input projects/56-idle-costs/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use a single currency. Treat the ledger as an upper bound. Confirm dependencies, snapshots, retention and reservation terms with owners before any action.

| Field | Type | Example or record fields |
|---|---|---|
| `minimum_days` | Integer | `60` |
| `resources` | Array | id, kind, attached, idle_days, monthly_cents, protected, owner |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "kept": {
    "vol1": "grace period"
  },
  "monthly_cents_by_owner": {},
  "annualized_cents": 0
}
```

**Exception result** · `review` after changing `minimum_days` in the sample.

```json
[
  {
    "asset": "vol1",
    "owner": "platform",
    "estimated_cents": 1600
  }
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_56`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
