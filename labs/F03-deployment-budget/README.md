# F03 · Pre-deployment cost gate

Compare before and after resource quantities, derive deployment cost deltas and require a scoped independent approval for over-budget releases.

[![Component estimate and Approved allowance feed Measure cost delta. Output and review paths show Change breakdown and Approval required.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py F03` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Verify price validity and authorization against the final change.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py F03 --out report-F03
python portfolio.py F03 --exception --out review-F03
python portfolio.py F03 --input labs/F03-deployment-budget/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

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

The normal run should return `ready` and the following result.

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

Change `approved_change` as shown in the exception file. Expect `review` with these findings.

```json
[
  "Budget approval needed"
]
```

Run `python -m unittest discover -s tests_local -k test_F03` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[FinOps Framework](https://www.finops.org/framework/) / [Azure CAF](https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/)

**Review owner** · Release manager

**Evidence** · Cost delta and change approval

**Escalation** · Right-size the proposal or attach a reviewed budget exception.
