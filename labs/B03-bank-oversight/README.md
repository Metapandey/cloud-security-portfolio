# B03 · Bank oversight register

Turn a supplier register into a sorted calendar of vendor reviews, rehearsals and exit-plan gaps.

[![Supplier register and Review intervals feed Calculate due dates. Output and review paths show Oversight schedule and Late evidence.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py B03` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Verify the supplier evidence and rehearsal scope before closure.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py B03 --out report-B03
python portfolio.py B03 --exception --out review-B03
python portfolio.py B03 --input labs/B03-bank-oversight/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Intervals are internal examples. Confirm the applicable supervisory regime and vendor contracts separately.

| Field | Type | Example or record fields |
|---|---|---|
| `as_of` | Text | `2026-03-01` |
| `rehearsal_days` | Integer | `180` |
| `vendors` | Array | id, owner, last_review, interval_days, rehearsal, exit_plan |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
[
  {
    "supplier": "storage",
    "task": "last_review",
    "owner": "risk",
    "deadline": "2026-04-01",
    "remaining": 31
  },
  {
    "supplier": "storage",
    "task": "rehearsal",
    "owner": "risk",
    "deadline": "2026-08-09",
    "remaining": 161
  }
]
```

Change `as_of` as shown in the exception file. Expect `review` with these findings.

```json
[
  {
    "supplier": "storage",
    "task": "last_review",
    "owner": "risk",
    "deadline": "2026-04-01",
    "remaining": -35
  }
]
```

Run `python -m unittest discover -s tests_local -k test_B03` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[RBI IT governance](https://www.rbi.org.in/Scripts/BS_ViewMasterDirections.aspx?id=12562) / [ISO 27001](https://www.iso.org/standard/27001) / [CSA CCM](https://cloudsecurityalliance.org/research/cloud-controls-matrix)

**Review owner** · Risk lead

**Evidence** · Supplier review register

**Escalation** · Record a responsible owner and schedule any overdue reviews.
