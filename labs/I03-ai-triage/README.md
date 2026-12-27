# I03 · AI incident monitoring

Calculate release-specific policy regressions against baseline traffic. Generate incident records and distinguish low sample sizes from confirmed quality regressions.

[![Model baseline and Release counters feed Compare versions. Output and review paths show Error trend and Rate regression.](architecture.svg)](architecture.svg)

Run `python walkthrough.py I03` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Use comparable traffic groups before attributing a regression to a release.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py I03 --out report-I03
python portfolio.py I03 --exception --out review-I03
python portfolio.py I03 --input labs/I03-ai-triage/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

A sensitive signal takes precedence over volume gates. Work with aggregates only. Verify a candidate rollback version with operations before changing routing.

| Field | Type | Example or record fields |
|---|---|---|
| `baselines` | Array | model, requests, blocked, previous |
| `batches` | Array | id, model, release, requests, blocked, sensitive |
| `minimum` | Integer | `100` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
[
  {
    "model": "summarizer",
    "release": "2",
    "blocked_pct": 3.0,
    "status": "stable"
  }
]
```

**Exception result** · `review` after changing `batches` in the sample.

```json
[
  {
    "model": "summarizer",
    "release": "2",
    "prior": "1",
    "action": "Immediate privacy review"
  }
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_I03`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[MITRE ATLAS](https://atlas.mitre.org/) / [OWASP LLM Top 10](https://genai.owasp.org/llm-top-10/)

**Review owner** · AI safety lead

**Evidence** · Model version and aggregate counters

**Escalation** · Pause rollout for review and preserve redacted decision IDs.
