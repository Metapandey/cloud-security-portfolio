# 32 · Intune and endpoint management

Reconcile an endpoint inventory with a version floor and required safeguards. Create a staged update schedule that keeps noncompliant devices out of the release.

[![Device inventory and Version floor feed Select update ring. Output and review paths show Deployment batches and Remediation queue.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 32` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Use a separate pilot and rollback test before deploying a real update.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 32 --out report-32
python portfolio.py 32 --exception --out review-32
python portfolio.py 32 --input projects/32-endpoint-rollout/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Use dotted integer versions. Check the first device as a pilot before processing each batch. Re-enrol unmanaged endpoints and refresh stale inventory before retrying.

| Field | Type | Example or record fields |
|---|---|---|
| `version` | Text | `11.2` |
| `batch` | Integer | `2` |
| `devices` | Array | id, version, encrypted, managed, seen_days |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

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

Change `devices` as shown in the exception file. Expect `review` with these findings.

```json
[
  "pc3"
]
```

Run `python -m unittest discover -s tests_local -k test_32` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
