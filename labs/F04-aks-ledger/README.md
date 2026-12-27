# F04 · AKS chargeback

Price namespace usage from metered CPU and memory pools. Keep idle capacity separate and reconcile every cent to the invoice.

[![Namespace usage and Shared capacity feed Allocate pool costs. Output and review paths show Team chargeback and Capacity shortfall.](architecture.svg)](architecture.svg)

Run `python walkthrough.py F04` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Account for idle capacity and equal measurement intervals.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py F04 --out report-F04
python portfolio.py F04 --exception --out review-F04
python portfolio.py F04 --input labs/F04-aks-ledger/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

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

**Sample result** · `ready`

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

**Exception result** · `review` after changing `cpu_capacity` in the sample.

```json
[
  "cpu"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_F04`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[FinOps Framework](https://www.finops.org/framework/) / [Azure Well-Architected](https://learn.microsoft.com/en-us/azure/well-architected/)

**Review owner** · AKS owner

**Evidence** · Namespace ledger

**Escalation** · Reconcile capacity and namespace requests before issuing a statement.
