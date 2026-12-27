# 48 · LLM evaluation and guardrails

Score labelled response fixtures for required terms, forbidden disclosures and unsupported citations. Compare results against a release threshold.

[![Labeled cases and Quality floor feed Score responses. Output and review paths show Release score and Failed expectation.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 48` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · The small fixture is a regression check. Add held-out cases for quality claims.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 48 --out report-48
python portfolio.py 48 --exception --out review-48
python portfolio.py 48 --input projects/48-guardrail-evaluation/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Only counts leave the evaluator. A forbidden match or missing citation blocks release regardless of aggregate score. Exact string comparison cannot assess meaning or factual correctness.

| Field | Type | Example or record fields |
|---|---|---|
| `minimum_pct` | Integer | `90` |
| `cases` | Array | id, text, required, forbidden, cited, allowed |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "score_pct": 100.0,
  "cases": [
    {
      "case": "fact1",
      "missing": 0,
      "forbidden_hits": 0,
      "citation_ok": true,
      "passed": true
    }
  ]
}
```

Change `cases` as shown in the exception file. Expect `review` with these findings.

```json
[
  "fact2",
  "Quality floor"
]
```

Run `python -m unittest discover -s tests_local -k test_48` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
