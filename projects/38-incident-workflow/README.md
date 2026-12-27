# 38 · End-to-end security incident response

Replay an incident journal as a state machine. Track custody, require independent approval before containment and compute response and recovery times.

[![Case journal and Approval rules feed Replay transitions. Output and review paths show Accepted timeline and Invalid transition.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 38` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · The journal records decisions but does not execute containment actions.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 38 --out report-38
python portfolio.py 38 --exception --out review-38
python portfolio.py 38 --input projects/38-incident-workflow/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Supply one case per journal in chronological order. Stop at the first invalid transition. Retain primary evidence outside this tool. Metrics describe validated milestones only.

| Field | Type | Example or record fields |
|---|---|---|
| `case` | Text | `IR-7` |
| `events` | Array | action, actor, minute, reference |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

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

Change `events` as shown in the exception file. Expect `review` with these findings.

```json
[
  "Invalid transition at E3",
  "Next step approved"
]
```

Run `python -m unittest discover -s tests_local -k test_38` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
