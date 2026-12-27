# A02 · Model risk approval

Compare model evaluation results with release criteria, outstanding risks and reviewer independence. Generate a promotion record only for approved versions.

[![Release records and Evaluation floor feed Assess readiness. Output and review paths show Approval register and Held release.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py A02` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Confirm sign-off and evaluation independence outside the sample.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py A02 --out report-A02
python portfolio.py A02 --exception --out review-A02
python portfolio.py A02 --input labs/A02-model-release/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `promotion.json`. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

The manifest proposes versions only. Require independent validation of the model card, risk register and rollback availability before any deployment.

| Field | Type | Example or record fields |
|---|---|---|
| `minimum` | Array | id, pct |
| `releases` | Array | id, owner, reviewer, previous, evaluations, risks |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "approved": [
    {
      "version": "r1",
      "reviewer": "risk",
      "rollback": "r0"
    }
  ],
  "held": {}
}
```

Change `releases` as shown in the exception file. Expect `review` with these findings.

```json
[
  "r1"
]
```

Run `python -m unittest discover -s tests_local -k test_A02` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[ISO 42001](https://www.iso.org/standard/42001) / [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) / [MITRE ATLAS](https://atlas.mitre.org/)

**Review owner** · Model owner

**Evidence** · Evaluation report and decision

**Escalation** · Hold the release and rerun failed evaluations before promotion.
