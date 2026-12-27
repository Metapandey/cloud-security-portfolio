# L04 · Defensible records disposal

Join a retention schedule to a register of active holds and independent disposition approvals. Create a review queue and a separate preservation list.

[![Retention dates and Legal holds feed Check preservation. Output and review paths show Review candidates and Preserve or escalate.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py L04` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · No records are deleted. Obtain disposition authorization separately.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py L04 --out report-L04
python portfolio.py L04 --exception --out review-L04
python portfolio.py L04 --input labs/L04-disposition/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Expiry never overrides a hold. Recheck approvals and current obligations immediately before any disposition. This tool has no deletion capability.

| Field | Type | Example or record fields |
|---|---|---|
| `today` | Text | `2026-03-01` |
| `records` | Array | id, matter, expires, approvers |
| `held_matters` | Array | Values |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "preserve": {},
  "approval_needed": [],
  "eligible_for_review": [
    "rec1"
  ]
}
```

Change `held_matters` as shown in the exception file. Expect `review` with these findings.

```json
[
  "rec1"
]
```

Run `python -m unittest discover -s tests_local -k test_L04` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng) / [ISO 27701](https://www.iso.org/standard/27701)

**Review owner** · Records manager

**Evidence** · Disposition record

**Escalation** · Preserve the record and request an authorized disposition review.
