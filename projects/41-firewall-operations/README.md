# 41 · Firewall and IDPS operations

Consolidate appliance event exports into deduplicated incidents by sensor and rule. Route high severity groups to an owner and track delayed acknowledgments.

[![Sensor events and Response target feed Group by rule. Output and review paths show On-call queue and Overdue response.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 41` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Validate sensor clocks and alert ownership before using the SLA results.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 41 --out report-41
python portfolio.py 41 --exception --out review-41
python portfolio.py 41 --input projects/41-firewall-operations/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

All timestamps and the acknowledgment target are in minutes. Investigate overdue groups before changing any rule. Silent suppression is never applied.

| Field | Type | Example or record fields |
|---|---|---|
| `now` | Integer | `50` |
| `sla` | Integer | `15` |
| `rules` | Array | id, owner, severity |
| `events` | Array | id, sensor, rule, minute, ack |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
[
  {
    "sensor": "fw1",
    "rule": "SIG1",
    "owner": "ops",
    "severity": 4,
    "count": 2,
    "open": 1,
    "oldest": 8
  }
]
```

Change `now` as shown in the exception file. Expect `review` with these findings.

```json
[
  {
    "sensor": "fw1",
    "rule": "SIG1",
    "owner": "ops",
    "severity": 4,
    "count": 2,
    "open": 1,
    "oldest": 28
  }
]
```

Run `python -m unittest discover -s tests_local -k test_41` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
