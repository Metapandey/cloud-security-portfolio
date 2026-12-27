# 43 · AVD network security and resilience

Calculate virtual desktop capacity after losing each zone. Exclude pools with public access or inaccessible profile storage and report exactly how many sessions cannot move.

[![Host pools and Session demand feed Model a zone loss. Output and review paths show Usable capacity and Session shortfall.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 43` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Check actual host start times and profile storage failover.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 43 --out report-43
python portfolio.py 43 --exception --out review-43
python portfolio.py 43 --input projects/43-avd-continuity/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Demand is concurrent sessions. Only independently reachable profile stores count. Verify sign-in and profile attachment manually before changing host assignments.

| Field | Type | Example or record fields |
|---|---|---|
| `pools` | Array | id, zone, capacity, private, profiles |
| `demand` | Integer | `25` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "usable": 65,
  "excluded": [],
  "shortfall_by_failure": {
    "one": 0,
    "two": 0
  }
}
```

**Exception result** · `review` after changing `demand` in the sample.

```json
[
  "two"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_43`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
