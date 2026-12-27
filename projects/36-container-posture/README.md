# 36 · CSPM and container security

Apply a hardening baseline to supplied container manifests and produce a reviewable securityContext patch per workload.

[![Workload manifests and Pod baseline feed Compare settings. Output and review paths show Patch proposals and Workload review.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 36` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Check application compatibility and admission policies before applying a patch.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 36 --out report-36
python portfolio.py 36 --exception --out review-36
python portfolio.py 36 --input projects/36-container-posture/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `patches.json`. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Normalize Deployment container contexts to the sample shape. Each value in patches.json is a strategic merge patch for a Deployment. Check volume permissions and startup probes before accepting a change. The tool does not contact Kubernetes.

| Field | Type | Example or record fields |
|---|---|---|
| `workloads` | Array | id, containers |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "total": 1,
  "changes": {}
}
```

Change `workloads` as shown in the exception file. Expect `review` with these findings.

```json
[
  "worker"
]
```

Run `python -m unittest discover -s tests_local -k test_36` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
