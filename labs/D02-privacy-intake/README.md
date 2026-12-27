# D02 · Privacy rights intake

Scope privacy requests to a data map and reconcile reviewed sources. Produce a request queue with internal deadlines and no subject identifiers.

[![Request queue and Data inventory feed Plan response. Output and review paths show Review timeline and Verification gap.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py D02` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Validate identity and jurisdiction outside this sample.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py D02 --out report-D02
python portfolio.py D02 --exception --out review-D02
python portfolio.py D02 --input labs/D02-privacy-intake/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Use synthetic subject aliases. The tool withholds source names for unverified requests. Review deadlines with privacy counsel for the applicable jurisdiction. No personal records are released.

| Field | Type | Example or record fields |
|---|---|---|
| `today` | Text | `2026-04-10` |
| `inventory` | Array | id, subjects |
| `requests` | Array | id, subject, verified, due, reviewer, complete |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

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

Change `requests` as shown in the exception file. Expect `review` with these findings.

```json
[
  "req1"
]
```

Run `python -m unittest discover -s tests_local -k test_D02` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[India DPDP](https://www.meity.gov.in/data-protection-framework) / [GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng) / [ISO 27701](https://www.iso.org/standard/27701)

**Review owner** · Privacy lead

**Evidence** · Request and source register

**Escalation** · Verify scope with the privacy lead and reconcile missing sources before release.
