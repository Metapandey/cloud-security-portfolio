# 38 · End-to-end security incident response

Replay an incident journal as a state machine. Track custody, require independent approval before containment and compute response and recovery times.

[![Case journal and Approval rules feed Replay transitions. Output and review paths show Accepted timeline and Invalid transition.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 38` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · The journal records decisions but does not execute containment actions.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 38 --out report-38
python portfolio.py 38 --exception --out review-38
python portfolio.py 38 --input projects/38-incident-workflow/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Supply one case per journal in chronological order. Stop at the first invalid transition. Retain primary evidence outside this tool. Metrics describe validated milestones only.

| Field | Type | Example or record fields |
|---|---|---|
| `case` | Text | `IR-7` |
| `events` | Array | action, actor, minute, reference |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "case": "IR-7",
  "accepted": {
    "opened": {
      "action": "opened",
      "actor": "analyst",
      "minute": 0,
      "reference": "E0"
    },
    "preserved": {
      "action": "preserved",
      "actor": "analyst",
      "minute": 10,
      "reference": "E1"
    },
    "approved": {
      "action": "approved",
      "actor": "lead",
      "minute": 20,
      "reference": "E2"
    },
    "contained": {
      "action": "contained",
      "actor": "analyst",
      "minute": 30,
      "reference": "E3"
    },
    "restored": {
      "action": "restored",
      "actor": "analyst",
      "minute": 40,
      "reference": "E4"
    },
    "reviewed": {
      "action": "reviewed",
      "actor": "analyst",
      "minute": 50,
      "reference": "E5"
    }
  },
  "elapsed_minutes": {
    "contained": 30,
    "restored": 40
  }
}
```

**Exception result** · `review` after changing `events` in the sample.

```json
[
  "Invalid transition at E3",
  "Next step approved"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_38`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
