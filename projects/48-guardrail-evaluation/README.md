# 48 · LLM evaluation and guardrails

Score labelled response fixtures for required terms, forbidden disclosures and unsupported citations. Compare results against a release threshold.

[![Labeled cases and Quality floor feed Score responses. Output and review paths show Release score and Failed expectation.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 48` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · The small fixture is a regression check. Add held-out cases for quality claims.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 48 --out report-48
python portfolio.py 48 --exception --out review-48
python portfolio.py 48 --input projects/48-guardrail-evaluation/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Only counts leave the evaluator. A forbidden match or missing citation blocks release regardless of aggregate score. Exact string comparison cannot assess meaning or factual correctness.

| Field | Type | Example or record fields |
|---|---|---|
| `minimum_pct` | Integer | `90` |
| `cases` | Array | id, text, required, forbidden, cited, allowed |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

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

**Exception result** · `review` after changing `cases` in the sample.

```json
[
  "fact2",
  "Quality floor"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_48`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
