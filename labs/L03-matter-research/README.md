# L03 · Legal AI research assistant

Retrieve passages from one authorized matter, reconcile each citation against the review list and release a cited draft within its cost limit.

[![Matter permissions and Document excerpts feed Filter and rank. Output and review paths show Cited draft and No authorized source.](architecture.svg)](architecture.svg)

Run `python walkthrough.py L03` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · The draft requires legal review and does not verify legal authority.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py L03 --out report-L03
python portfolio.py L03 --exception --out review-L03
python portfolio.py L03 --input labs/L03-matter-research/sample.json
```

Each new output directory contains `report.html` and `result.json`. Additional files for one or both runs include `draft.txt`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Membership and reviewed reference IDs must come from trusted records. A quote is charged once per source. The draft contains verbatim supporting material for counsel to review. No legal advice is generated.

| Field | Type | Example or record fields |
|---|---|---|
| `allowed` | Array | Values |
| `matter` | Text | `M1` |
| `documents` | Array | id, matter, text, price |
| `question` | Text | `What is the retention period?` |
| `reviewed` | Array | Values |
| `limit` | Integer | `10` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "cost_cents": 5,
  "references": [
    "brief"
  ]
}
```

**Exception result** · `review` after changing `matter`, `question` in the sample.

```json
[
  "No authorized source"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_L03`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[OWASP LLM Top 10](https://genai.owasp.org/llm-top-10/) / [MITRE ATLAS](https://atlas.mitre.org/) / [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) / [ISO 27701](https://www.iso.org/standard/27701)

**Review owner** · Matter lead

**Evidence** · Matter IDs, source references and review decision

**Escalation** · Remove out-of-scope sources, regenerate the draft and ask counsel to review citations.
