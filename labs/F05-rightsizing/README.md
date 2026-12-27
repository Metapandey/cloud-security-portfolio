# F05 · Cost recommendation assistant

Rank owner-reviewed rightsizing proposals using measured CPU and memory percentiles. A local statistical policy estimates savings and explains each exclusion.

[![Usage history and Retention safeguards feed Rank opportunities. Output and review paths show Advisory queue and Owner review.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py F05` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Verify peak demand and commitments before resizing any workload.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py F05 --out report-F05
python portfolio.py F05 --exception --out review-F05
python portfolio.py F05 --input labs/F05-rightsizing/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Supply one observation of each metric per day. The assistant uses a deterministic statistical policy. Confirm latency, burst behavior and committed-use terms before acting. It does not resize resources.

| Field | Type | Example or record fields |
|---|---|---|
| `days` | Integer | `7` |
| `resources` | Array | id, owner, critical, current_cents, smaller_cents, cpu, memory |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "proposals": [
    {
      "id": "worker",
      "owner": "team",
      "cpu_p95": 14,
      "memory_p95": 35,
      "estimated_monthly_cents": 1400
    }
  ],
  "holds": {}
}
```

Change `resources` as shown in the exception file. Expect `review` with these findings.

```json
[
  "worker"
]
```

Run `python -m unittest discover -s tests_local -k test_F05` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[FinOps Framework](https://www.finops.org/framework/) / [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework)

**Review owner** · Service owner

**Evidence** · Recommendation and exclusion reason

**Escalation** · Exclude critical assets and ask the owner to validate the recommendation.
