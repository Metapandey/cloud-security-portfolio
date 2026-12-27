# 50 · Azure OpenAI and AI Foundry applications

Build a chat-completion request with an output cap. Run extractive summarization locally or inspect an exported completion without submitting a prompt to any provider.

[![Source document and Recorded completion feed Check grounding. Output and review paths show Cited answer and Unsupported text.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 50` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · The adapter uses recorded text. It never calls a hosted model.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 50 --out report-50
python portfolio.py 50 --exception --out review-50
python portfolio.py 50 --input projects/50-foundry-client/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

The local engine uses lexical retrieval and a word budget. Recorded mode checks the choices array of a sanitized chat completion. max_completion_tokens is a request field, not a local token estimate. No endpoint, credentials or hosted model calls are included.

| Field | Type | Example or record fields |
|---|---|---|
| `deployment` | Text | `local-summary` |
| `question` | Text | `Who approves leave requests?` |
| `source` | Text | `Leave requests require manager approval. Managers reply in two days.` |
| `limit` | Integer | `16` |
| `mode` | Text | `local` |
| `completion` | Object | See sample |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "deployment": "local-summary",
  "messages": 2,
  "output_cap": 16,
  "answer": "Leave requests require manager approval."
}
```

**Exception result** · `review` after changing `mode`, `completion` in the sample.

```json
[
  "Unsupported, truncated or oversized completion"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_50`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
