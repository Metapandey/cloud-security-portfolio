# 45 · AI governance and adoption

Allocate limited licenses to trained, approved cohorts. Track unassigned seats, waitlists and activation rates by department.

[![Seat inventory and Training roster feed Allocate capacity. Output and review paths show Seat assignments and Consent or training.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 45` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Confirm consent records and current licensing before making assignments.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 45 --out report-45
python portfolio.py 45 --exception --out review-45
python portfolio.py 45 --input projects/45-adoption-planner/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Active users receive priority only if eligible. An active user without an allocation triggers review. Use aliases and aggregate reports before sharing.

| Field | Type | Example or record fields |
|---|---|---|
| `seats` | Integer | `2` |
| `people` | Array | id, department, trained, approved, active |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "allocated": [
    "a",
    "b"
  ],
  "waitlist": [],
  "training_or_consent": [],
  "unused": 0,
  "departments": {
    "IT": {
      "headcount": 2,
      "assigned": 2,
      "active": 1,
      "activation_pct": 50.0
    }
  }
}
```

**Exception result** · `review` after changing `seats` in the sample.

```json
[
  "a"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_45`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
