# F05 · Cost recommendation assistant

Rank owner-reviewed rightsizing proposals using measured CPU and memory percentiles. A local statistical policy estimates savings and explains each exclusion.

[![Usage history and Retention safeguards feed Rank opportunities. Output and review paths show Advisory queue and Owner review.](architecture.svg)](architecture.svg)

Run `python walkthrough.py F05` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Verify peak demand and commitments before resizing any workload.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py F05 --out report-F05
python portfolio.py F05 --exception --out review-F05
python portfolio.py F05 --input labs/F05-rightsizing/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Supply one observation of each metric per day. The assistant uses a deterministic statistical policy. Confirm latency, burst behavior and committed-use terms before acting. It does not resize resources.

| Field | Type | Example or record fields |
|---|---|---|
| `days` | Integer | `7` |
| `resources` | Array | id, owner, critical, current_cents, smaller_cents, cpu, memory |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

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

**Exception result** · `review` after changing `resources` in the sample.

```json
[
  "worker"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_F05`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[FinOps Framework](https://www.finops.org/framework/) / [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework)

**Review owner** · Service owner

**Evidence** · Recommendation and exclusion reason

**Escalation** · Exclude critical assets and ask the owner to validate the recommendation.
