# 49 · AI workload network security

Compile a private inference endpoint inventory into a Kubernetes egress NetworkPolicy. Reject public, ambiguous or unapproved destinations.

[![Endpoint list and Approved namespace feed Check private routes. Output and review paths show Proposed policy and Unknown endpoint.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 49` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Verify actual DNS resolution and egress enforcement separately.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 49 --out report-49
python portfolio.py 49 --exception --out review-49
python portfolio.py 49 --input projects/49-ai-network-policy/sample.json
```

Each new output directory contains `report.html` and `result.json`. Additional files for one or both runs include `network-policy.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

The manifest selects app=inference pods. It deliberately omits DNS and other dependencies. Confirm namespace, CNI support and additive policies before a sandbox rollout. A private IP alone does not verify endpoint identity.

| Field | Type | Example or record fields |
|---|---|---|
| `namespace` | Text | `ai` |
| `approved` | Array | Values |
| `endpoints` | Array | id, ip, port |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "approved": 1,
  "rejected": []
}
```

**Exception result** · `review` after changing `endpoints` in the sample.

```json
[
  "unknown"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_49`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
