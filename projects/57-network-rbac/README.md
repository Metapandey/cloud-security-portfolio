# 57 · VNet and RBAC troubleshooting

Explain service access outcomes using a supplied network route and a hierarchical role assignment model. Separate route gaps from missing permissions in a root cause report.

[![Route table and Role assignments feed Trace request. Output and review paths show Decision trace and Missing access.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 57` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Validate runtime identity and route propagation separately.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 57 --out report-57
python portfolio.py 57 --exception --out review-57
python portfolio.py 57 --input projects/57-network-rbac/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

In the exception fixture, the route no longer includes the service and a similarly named sibling scope does not grant access. Restore the intended prefix and parent scope in the input and rerun. No live probes or role changes are made.

| Field | Type | Example or record fields |
|---|---|---|
| `routes` | Array | Values |
| `grants` | Array | principal, scope, actions |
| `requests` | Array | id, principal, scope, action, destination |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "job1": []
}
```

Change `routes`, `grants` as shown in the exception file. Expect `review` with these findings.

```json
[
  "job1"
]
```

Run `python -m unittest discover -s tests_local -k test_57` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
