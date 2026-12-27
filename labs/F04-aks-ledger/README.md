# F04 · AKS chargeback

Price namespace usage from metered CPU and memory pools. Keep idle capacity separate and reconcile every cent to the invoice.

[![Namespace usage and Shared capacity feed Allocate pool costs. Output and review paths show Team chargeback and Capacity shortfall.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py F04` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Account for idle capacity and equal measurement intervals.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py F04 --out report-F04
python portfolio.py F04 --exception --out review-F04
python portfolio.py F04 --input labs/F04-aks-ledger/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Use core hours and GiB hours from the same window. If usage exceeds allocatable capacity the ledger is withheld. Review idle cost with the cluster owner.

| Field | Type | Example or record fields |
|---|---|---|
| `cpu_capacity` | Integer | `100` |
| `memory_capacity` | Integer | `200` |
| `cpu_cents` | Integer | `123` |
| `memory_cents` | Integer | `110` |
| `namespaces` | Array | id, cpu, memory |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "app": {
    "cpu": 37,
    "memory": 25,
    "total": 62
  },
  "ml": {
    "cpu": 74,
    "memory": 60,
    "total": 134
  },
  "idle": {
    "cpu": 12,
    "memory": 25,
    "total": 37
  }
}
```

Change `cpu_capacity` as shown in the exception file. Expect `review` with these findings.

```json
[
  "cpu"
]
```

Run `python -m unittest discover -s tests_local -k test_F04` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[FinOps Framework](https://www.finops.org/framework/) / [Azure Well-Architected](https://learn.microsoft.com/en-us/azure/well-architected/)

**Review owner** · AKS owner

**Evidence** · Namespace ledger

**Escalation** · Reconcile capacity and namespace requests before issuing a statement.
