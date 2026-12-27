# 43 · AVD network security and resilience

Calculate virtual desktop capacity after losing each zone. Exclude pools with public access or inaccessible profile storage and report exactly how many sessions cannot move.

[![Host pools and Session demand feed Model a zone loss. Output and review paths show Usable capacity and Session shortfall.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 43` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Check actual host start times and profile storage failover.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 43 --out report-43
python portfolio.py 43 --exception --out review-43
python portfolio.py 43 --input projects/43-avd-continuity/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Demand is concurrent sessions. Only independently reachable profile stores count. Verify sign-in and profile attachment manually before changing host assignments.

| Field | Type | Example or record fields |
|---|---|---|
| `pools` | Array | id, zone, capacity, private, profiles |
| `demand` | Integer | `25` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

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

Change `demand` as shown in the exception file. Expect `review` with these findings.

```json
[
  "two"
]
```

Run `python -m unittest discover -s tests_local -k test_43` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
