# 35 · Vulnerability management

Turn an existing remediation register into a capacity-limited patch queue. Group supplied tickets by asset, reserve capacity for overdue work and calculate due dates.

[![Ticket register and Owner capacity feed Schedule work. Output and review paths show Assigned slots and Overflow backlog.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 35` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Reprioritize using asset criticality when the queue exceeds available slots.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 35 --out report-35
python portfolio.py 35 --exception --out review-35
python portfolio.py 35 --input projects/35-remediation-queue/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

This manages supplied tickets only. Deadlines are illustrative calendar days. A slot covers one asset per owner. Attach test and rollback evidence to the original tickets before closing them.

| Field | Type | Example or record fields |
|---|---|---|
| `today` | Text | `2026-04-15` |
| `slots` | Integer | `2` |
| `tickets` | Array | id, asset, owner, severity, opened, resolved |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "scheduled": [
    {
      "owner": "IT",
      "asset": "workstation",
      "tickets": [
        "V1",
        "V2"
      ],
      "due": "2026-04-19"
    }
  ],
  "backlog": []
}
```

**Exception result** · `review` after changing `today` in the sample.

```json
[
  "workstation"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_35`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
