# I03 · AI incident monitoring

Calculate release-specific policy regressions against baseline traffic. Generate incident records and distinguish low sample sizes from confirmed quality regressions.

[![Model baseline and Release counters feed Compare versions. Output and review paths show Error trend and Rate regression.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py I03` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Use comparable traffic groups before attributing a regression to a release.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py I03 --out report-I03
python portfolio.py I03 --exception --out review-I03
python portfolio.py I03 --input labs/I03-ai-triage/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

A sensitive signal takes precedence over volume gates. Work with aggregates only. Verify a candidate rollback version with operations before changing routing.

| Field | Type | Example or record fields |
|---|---|---|
| `baselines` | Array | model, requests, blocked, previous |
| `batches` | Array | id, model, release, requests, blocked, sensitive |
| `minimum` | Integer | `100` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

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

Change `batches` as shown in the exception file. Expect `review` with these findings.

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

Run `python -m unittest discover -s tests_local -k test_I03` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[MITRE ATLAS](https://atlas.mitre.org/) / [OWASP LLM Top 10](https://genai.owasp.org/llm-top-10/)

**Review owner** · AI safety lead

**Evidence** · Model version and aggregate counters

**Escalation** · Pause rollout for review and preserve redacted decision IDs.
