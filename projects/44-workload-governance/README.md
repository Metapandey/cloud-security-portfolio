# 44 · AI governance and workload security

Compare a workload register against model and data policies. Generate an approval queue with a separate reason for each exception.

[![Model catalog and Workload requests feed Compare approvals. Output and review paths show Approved workloads and Policy exception.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 44` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Model approval still needs an owner and periodic re-evaluation.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 44 --out report-44
python portfolio.py 44 --exception --out review-44
python portfolio.py 44 --input projects/44-workload-governance/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Treat classes and regions as explicit allowlists. Have each owner accept a revised model card before release.

| Field | Type | Example or record fields |
|---|---|---|
| `models` | Array | id, classes, regions, logging |
| `workloads` | Array | id, owner, model, region, classification, managed_identity |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "approved": 1,
  "exceptions": []
}
```

**Exception result** · `review` after changing `models` in the sample.

```json
[
  "case1"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_44`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
