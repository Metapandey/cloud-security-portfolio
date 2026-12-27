# 49 · AI workload network security

Compile a private inference endpoint inventory into a Kubernetes egress NetworkPolicy. Reject public, ambiguous or unapproved destinations.

```mermaid
flowchart LR
    A["Endpoint register"] --> B["Private route validation"] --> C["Network policy"]
```

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 49 --out report-49
python portfolio.py 49 --exception --out review-49
python portfolio.py 49 --input projects/49-ai-network-policy/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `network-policy.json`. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

The manifest selects app=inference pods. It deliberately omits DNS and other dependencies. Confirm namespace, CNI support and additive policies before a sandbox rollout. A private IP alone does not verify endpoint identity.

| Field | Type | Example or record fields |
|---|---|---|
| `namespace` | Text | `ai` |
| `approved` | Array | Values |
| `endpoints` | Array | id, ip, port |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "approved": 1,
  "rejected": []
}
```

Change `endpoints` as shown in the exception file. Expect `review` with these findings.

```json
[
  "unknown"
]
```

Run `python -m unittest discover -s tests_local -k test_49` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
