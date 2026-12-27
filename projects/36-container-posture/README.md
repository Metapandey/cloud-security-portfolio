# 36 · CSPM and container security

Apply a hardening baseline to supplied container manifests and produce a reviewable securityContext patch per workload.

[![Workload manifests and Pod baseline feed Compare settings. Output and review paths show Patch proposals and Workload review.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 36` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Check application compatibility and admission policies before applying a patch.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 36 --out report-36
python portfolio.py 36 --exception --out review-36
python portfolio.py 36 --input projects/36-container-posture/sample.json
```

Each new output directory contains `report.html` and `result.json`. Additional files for one or both runs include `patches.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Normalize Deployment container contexts to the sample shape. Each value in patches.json is a strategic merge patch for a Deployment. Check volume permissions and startup probes before accepting a change. The tool does not contact Kubernetes.

| Field | Type | Example or record fields |
|---|---|---|
| `workloads` | Array | id, containers |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "total": 1,
  "changes": {}
}
```

**Exception result** · `review` after changing `workloads` in the sample.

```json
[
  "worker"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_36`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
