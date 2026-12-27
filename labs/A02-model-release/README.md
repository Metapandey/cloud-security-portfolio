# A02 · Model risk approval

Compare model evaluation results with release criteria, outstanding risks and reviewer independence. Generate a promotion record only for approved versions.

[![Release records and Evaluation floor feed Assess readiness. Output and review paths show Approval register and Held release.](architecture.svg)](architecture.svg)

Run `python walkthrough.py A02` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Confirm sign-off and evaluation independence outside the sample.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py A02 --out report-A02
python portfolio.py A02 --exception --out review-A02
python portfolio.py A02 --input labs/A02-model-release/sample.json
```

Each new output directory contains `report.html` and `result.json`. Additional files for one or both runs include `promotion.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

The manifest proposes versions only. Require independent validation of the model card, risk register and rollback availability before any deployment.

| Field | Type | Example or record fields |
|---|---|---|
| `minimum` | Array | id, pct |
| `releases` | Array | id, owner, reviewer, previous, evaluations, risks |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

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

**Exception result** · `review` after changing `releases` in the sample.

```json
[
  "r1"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_A02`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[ISO 42001](https://www.iso.org/standard/42001) / [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) / [MITRE ATLAS](https://atlas.mitre.org/)

**Review owner** · Model owner

**Evidence** · Evaluation report and decision

**Escalation** · Hold the release and rerun failed evaluations before promotion.
