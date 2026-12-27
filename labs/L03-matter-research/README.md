# L03 · Legal AI research assistant

Retrieve passages from one authorized matter, reconcile each citation against the review list and release a cited draft within its cost limit.

[![Matter permissions and Document excerpts feed Filter and rank. Output and review paths show Cited draft and No authorized source.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py L03` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · The draft requires legal review and does not verify legal authority.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py L03 --out report-L03
python portfolio.py L03 --exception --out review-L03
python portfolio.py L03 --input labs/L03-matter-research/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `draft.txt`. Output destinations must be new. Keep real data outside the checkout.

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

The normal run should return `ready` and the following result.

```json
{
  "cost_cents": 5,
  "references": [
    "brief"
  ]
}
```

Change `matter`, `question` as shown in the exception file. Expect `review` with these findings.

```json
[
  "No authorized source"
]
```

Run `python -m unittest discover -s tests_local -k test_L03` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[OWASP LLM Top 10](https://genai.owasp.org/llm-top-10/) / [MITRE ATLAS](https://atlas.mitre.org/) / [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) / [ISO 27701](https://www.iso.org/standard/27701)

**Review owner** · Matter lead

**Evidence** · Matter IDs, source references and review decision

**Escalation** · Remove out-of-scope sources, regenerate the draft and ask counsel to review citations.
