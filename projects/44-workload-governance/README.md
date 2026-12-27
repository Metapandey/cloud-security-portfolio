# 44 · AI governance and workload security

Compare a workload register against model and data policies. Generate an approval queue with a separate reason for each exception.

[![Model catalog and Workload requests feed Compare approvals. Output and review paths show Approved workloads and Policy exception.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 44` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Model approval still needs an owner and periodic re-evaluation.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 44 --out report-44
python portfolio.py 44 --exception --out review-44
python portfolio.py 44 --input projects/44-workload-governance/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Treat classes and regions as explicit allowlists. Have each owner accept a revised model card before release.

| Field | Type | Example or record fields |
|---|---|---|
| `models` | Array | id, classes, regions, logging |
| `workloads` | Array | id, owner, model, region, classification, managed_identity |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "approved": 1,
  "exceptions": []
}
```

Change `models` as shown in the exception file. Expect `review` with these findings.

```json
[
  "case1"
]
```

Run `python -m unittest discover -s tests_local -k test_44` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
