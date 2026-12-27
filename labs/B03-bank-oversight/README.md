# B03 · Bank oversight register

Turn a supplier register into a sorted calendar of vendor reviews, rehearsals and exit-plan gaps.

[![Supplier register and Review intervals feed Calculate due dates. Output and review paths show Oversight schedule and Late evidence.](architecture.svg)](architecture.svg)

Run `python walkthrough.py B03` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Verify the supplier evidence and rehearsal scope before closure.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py B03 --out report-B03
python portfolio.py B03 --exception --out review-B03
python portfolio.py B03 --input labs/B03-bank-oversight/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Intervals are internal examples. Confirm the applicable supervisory regime and vendor contracts separately.

| Field | Type | Example or record fields |
|---|---|---|
| `as_of` | Text | `2026-03-01` |
| `rehearsal_days` | Integer | `180` |
| `vendors` | Array | id, owner, last_review, interval_days, rehearsal, exit_plan |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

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

**Exception result** · `review` after changing `as_of` in the sample.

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

**Regression test** · `python -m unittest discover -s tests_local -k test_B03`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[RBI IT governance](https://www.rbi.org.in/Scripts/BS_ViewMasterDirections.aspx?id=12562) / [ISO 27001](https://www.iso.org/standard/27001) / [CSA CCM](https://cloudsecurityalliance.org/research/cloud-controls-matrix)

**Review owner** · Risk lead

**Evidence** · Supplier review register

**Escalation** · Record a responsible owner and schedule any overdue reviews.
