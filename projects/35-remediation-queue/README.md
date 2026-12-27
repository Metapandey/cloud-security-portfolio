# 35 · Vulnerability management

Turn an existing remediation register into a capacity-limited patch queue. Group supplied tickets by asset, reserve capacity for overdue work and calculate due dates.

[![Ticket register and Owner capacity feed Schedule work. Output and review paths show Assigned slots and Overflow backlog.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 35` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Reprioritize using asset criticality when the queue exceeds available slots.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 35 --out report-35
python portfolio.py 35 --exception --out review-35
python portfolio.py 35 --input projects/35-remediation-queue/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

This manages supplied tickets only. Deadlines are illustrative calendar days. A slot covers one asset per owner. Attach test and rollback evidence to the original tickets before closing them.

| Field | Type | Example or record fields |
|---|---|---|
| `today` | Text | `2026-04-15` |
| `slots` | Integer | `2` |
| `tickets` | Array | id, asset, owner, severity, opened, resolved |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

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

Change `today` as shown in the exception file. Expect `review` with these findings.

```json
[
  "workstation"
]
```

Run `python -m unittest discover -s tests_local -k test_35` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
