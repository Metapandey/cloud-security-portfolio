# L04 · Defensible records disposal

Join a retention schedule to a register of active holds and independent disposition approvals. Create a review queue and a separate preservation list.

[![Retention dates and Legal holds feed Check preservation. Output and review paths show Review candidates and Preserve or escalate.](architecture.svg)](architecture.svg)

Run `python walkthrough.py L04` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · No records are deleted. Obtain disposition authorization separately.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py L04 --out report-L04
python portfolio.py L04 --exception --out review-L04
python portfolio.py L04 --input labs/L04-disposition/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Expiry never overrides a hold. Recheck approvals and current obligations immediately before any disposition. This tool has no deletion capability.

| Field | Type | Example or record fields |
|---|---|---|
| `today` | Text | `2026-03-01` |
| `records` | Array | id, matter, expires, approvers |
| `held_matters` | Array | Values |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "preserve": {},
  "approval_needed": [],
  "eligible_for_review": [
    "rec1"
  ]
}
```

**Exception result** · `review` after changing `held_matters` in the sample.

```json
[
  "rec1"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_L04`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng) / [ISO 27701](https://www.iso.org/standard/27701)

**Review owner** · Records manager

**Evidence** · Disposition record

**Escalation** · Preserve the record and request an authorized disposition review.
