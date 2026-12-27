# 32 · Intune and endpoint management

Reconcile an endpoint inventory with a version floor and required safeguards. Create a staged update schedule that keeps noncompliant devices out of the release.

[![Device inventory and Version floor feed Select update ring. Output and review paths show Deployment batches and Remediation queue.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 32` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Use a separate pilot and rollback test before deploying a real update.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 32 --out report-32
python portfolio.py 32 --exception --out review-32
python portfolio.py 32 --input projects/32-endpoint-rollout/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use dotted integer versions. Check the first device as a pilot before processing each batch. Re-enrol unmanaged endpoints and refresh stale inventory before retrying.

| Field | Type | Example or record fields |
|---|---|---|
| `version` | Text | `11.2` |
| `batch` | Integer | `2` |
| `devices` | Array | id, version, encrypted, managed, seen_days |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "current": [
    "pc2"
  ],
  "rings": [
    [
      "pc1"
    ]
  ],
  "remediation": {}
}
```

**Exception result** · `review` after changing `devices` in the sample.

```json
[
  "pc3"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_32`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
