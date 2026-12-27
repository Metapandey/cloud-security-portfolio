# B05 · Bank recovery exercise

Reconcile restored ledger entries with a reference snapshot by transaction ID and amount. Report recovery and data-loss objectives separately.

[![Reference ledger and Restored ledger feed Reconcile balances. Output and review paths show Recovery timings and Ledger mismatch.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py B05` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Time objectives alone cannot confirm financial reconciliation.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py B05 --out report-B05
python portfolio.py B05 --exception --out review-B05
python portfolio.py B05 --input labs/B05-ledger-recovery/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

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

The normal run should return `ready` and the following result.

```json
{
  "recovery_minutes": 55,
  "loss_minutes": 4,
  "delta_cents": 0,
  "mismatches": []
}
```

Change `restored` as shown in the exception file. Expect `review` with these findings.

```json
[
  "Ledger"
]
```

Run `python -m unittest discover -s tests_local -k test_B05` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[RBI IT governance](https://www.rbi.org.in/Scripts/BS_ViewMasterDirections.aspx?id=12562) / [Azure Well-Architected](https://learn.microsoft.com/en-us/azure/well-architected/)

**Review owner** · Continuity lead

**Evidence** · Timed recovery exercise

**Escalation** · Repeat the restore with a newer point and reconcile before cutover.
