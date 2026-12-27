# D02 · Privacy rights intake

Scope privacy requests to a data map and reconcile reviewed sources. Produce a request queue with internal deadlines and no subject identifiers.

[![Request queue and Data inventory feed Plan response. Output and review paths show Review timeline and Verification gap.](architecture.svg)](architecture.svg)

Run `python walkthrough.py D02` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Validate identity and jurisdiction outside this sample.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py D02 --out report-D02
python portfolio.py D02 --exception --out review-D02
python portfolio.py D02 --input labs/D02-privacy-intake/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use synthetic subject aliases. The tool withholds source names for unverified requests. Review deadlines with privacy counsel for the applicable jurisdiction. No personal records are released.

| Field | Type | Example or record fields |
|---|---|---|
| `today` | Text | `2026-04-10` |
| `inventory` | Array | id, subjects |
| `requests` | Array | id, subject, verified, due, reviewer, complete |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
[
  {
    "request": "req1",
    "owner": "privacy",
    "days_left": 20,
    "status": "ready for reviewer",
    "missing": []
  }
]
```

**Exception result** · `review` after changing `requests` in the sample.

```json
[
  "req1"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_D02`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[India DPDP](https://www.meity.gov.in/data-protection-framework) / [GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng) / [ISO 27701](https://www.iso.org/standard/27701)

**Review owner** · Privacy lead

**Evidence** · Request and source register

**Escalation** · Verify scope with the privacy lead and reconcile missing sources before release.
