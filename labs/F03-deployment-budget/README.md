# F03 · Pre-deployment cost gate

Compare before and after resource quantities, derive deployment cost deltas and require a scoped independent approval for over-budget releases.

[![Component estimate and Approved allowance feed Measure cost delta. Output and review paths show Change breakdown and Approval required.](architecture.svg)](architecture.svg)

Run `python walkthrough.py F03` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Verify price validity and authorization against the final change.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py F03 --out report-F03
python portfolio.py F03 --exception --out review-F03
python portfolio.py F03 --input labs/F03-deployment-budget/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use cents per unit per hour and a billing period in hours. Use one hour for a flat monthly item. Supply an immutable change reference from trusted review records. Exit 1 stops a local pipeline. Never pass Terraform state or credentials.

| Field | Type | Example or record fields |
|---|---|---|
| `change` | Text | `R1` |
| `author` | Text | `dev` |
| `approver` | Text | `ops` |
| `approved_change` | Text | `R1` |
| `approved_limit` | Integer | `3000` |
| `tolerance` | Integer | `500` |
| `components` | Array | id, before, after, unit_cents, hours |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "before": 3800,
  "after": 6200,
  "delta": 2400,
  "by_component": {
    "pool": 3000,
    "storage": -600
  },
  "within_tolerance": false,
  "approved": true
}
```

**Exception result** · `review` after changing `approved_change` in the sample.

```json
[
  "Budget approval needed"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_F03`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[FinOps Framework](https://www.finops.org/framework/) / [Azure CAF](https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/)

**Review owner** · Release manager

**Evidence** · Cost delta and change approval

**Escalation** · Right-size the proposal or attach a reviewed budget exception.
