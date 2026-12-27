# 57 · VNet and RBAC troubleshooting

Explain service access outcomes using a supplied network route and a hierarchical role assignment model. Separate route gaps from missing permissions in a root cause report.

[![Route table and Role assignments feed Trace request. Output and review paths show Decision trace and Missing access.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 57` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Validate runtime identity and route propagation separately.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 57 --out report-57
python portfolio.py 57 --exception --out review-57
python portfolio.py 57 --input projects/57-network-rbac/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

In the exception fixture, the route no longer includes the service and a similarly named sibling scope does not grant access. Restore the intended prefix and parent scope in the input and rerun. No live probes or role changes are made.

| Field | Type | Example or record fields |
|---|---|---|
| `routes` | Array | Values |
| `grants` | Array | principal, scope, actions |
| `requests` | Array | id, principal, scope, action, destination |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "job1": []
}
```

**Exception result** · `review` after changing `routes`, `grants` in the sample.

```json
[
  "job1"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_57`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
