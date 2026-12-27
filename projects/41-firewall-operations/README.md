# 41 · Firewall and IDPS operations

Consolidate appliance event exports into deduplicated incidents by sensor and rule. Route high severity groups to an owner and track delayed acknowledgments.

[![Sensor events and Response target feed Group by rule. Output and review paths show On-call queue and Overdue response.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 41` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Validate sensor clocks and alert ownership before using the SLA results.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 41 --out report-41
python portfolio.py 41 --exception --out review-41
python portfolio.py 41 --input projects/41-firewall-operations/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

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

**Sample result** · `ready`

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

**Exception result** · `review` after changing `now` in the sample.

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

**Regression test** · `python -m unittest discover -s tests_local -k test_41`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
