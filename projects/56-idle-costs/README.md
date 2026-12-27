# 56 · Cost and unused resource scanner

Reconcile exported disk and public IP inventories with protection flags. Produce an owner-level opportunity ledger for idle resources.

[![Resource inventory and Retention rules feed Exclude protected items. Output and review paths show Owner cost estimate and Cleanup candidate.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 56` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Confirm dependencies and backup ownership before deleting any asset.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 56 --out report-56
python portfolio.py 56 --exception --out review-56
python portfolio.py 56 --input projects/56-idle-costs/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Use a single currency. Treat the ledger as an upper bound. Confirm dependencies, snapshots, retention and reservation terms with owners before any action.

| Field | Type | Example or record fields |
|---|---|---|
| `minimum_days` | Integer | `60` |
| `resources` | Array | id, kind, attached, idle_days, monthly_cents, protected, owner |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "kept": {
    "vol1": "grace period"
  },
  "monthly_cents_by_owner": {},
  "annualized_cents": 0
}
```

Change `minimum_days` as shown in the exception file. Expect `review` with these findings.

```json
[
  {
    "asset": "vol1",
    "owner": "platform",
    "estimated_cents": 1600
  }
]
```

Run `python -m unittest discover -s tests_local -k test_56` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
