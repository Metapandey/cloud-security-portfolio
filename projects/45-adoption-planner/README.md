# 45 · AI governance and adoption

Allocate limited licenses to trained, approved cohorts. Track unassigned seats, waitlists and activation rates by department.

[![Seat inventory and Training roster feed Allocate capacity. Output and review paths show Seat assignments and Consent or training.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 45` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Confirm consent records and current licensing before making assignments.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 45 --out report-45
python portfolio.py 45 --exception --out review-45
python portfolio.py 45 --input projects/45-adoption-planner/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Active users receive priority only if eligible. An active user without an allocation triggers review. Use aliases and aggregate reports before sharing.

| Field | Type | Example or record fields |
|---|---|---|
| `seats` | Integer | `2` |
| `people` | Array | id, department, trained, approved, active |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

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

Change `seats` as shown in the exception file. Expect `review` with these findings.

```json
[
  "a"
]
```

Run `python -m unittest discover -s tests_local -k test_45` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
