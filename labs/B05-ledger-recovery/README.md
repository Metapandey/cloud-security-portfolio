# B05 · Bank recovery exercise

Reconcile restored ledger entries with a reference snapshot by transaction ID and amount. Report recovery and data-loss objectives separately.

[![Reference ledger and Restored ledger feed Reconcile balances. Output and review paths show Recovery timings and Ledger mismatch.](architecture.svg)](architecture.svg)

Run `python walkthrough.py B05` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Time objectives alone cannot confirm financial reconciliation.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py B05 --out report-B05
python portfolio.py B05 --exception --out review-B05
python portfolio.py B05 --input labs/B05-ledger-recovery/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use compatible snapshots and minute offsets. The exception has matching totals but different entries. Resolve mismatches independently before cutover.

| Field | Type | Example or record fields |
|---|---|---|
| `reference` | Array | id, cents |
| `restored` | Array | id, cents |
| `outage` | Integer | `100` |
| `point` | Integer | `96` |
| `online` | Integer | `155` |
| `rto` | Integer | `60` |
| `rpo` | Integer | `5` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "recovery_minutes": 55,
  "loss_minutes": 4,
  "delta_cents": 0,
  "mismatches": []
}
```

**Exception result** · `review` after changing `restored` in the sample.

```json
[
  "Ledger"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_B05`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[RBI IT governance](https://www.rbi.org.in/Scripts/BS_ViewMasterDirections.aspx?id=12562) / [Azure Well-Architected](https://learn.microsoft.com/en-us/azure/well-architected/)

**Review owner** · Continuity lead

**Evidence** · Timed recovery exercise

**Escalation** · Repeat the restore with a newer point and reconcile before cutover.
