# 50 · Azure OpenAI and AI Foundry applications

Build a chat-completion request with an output cap. Run extractive summarization locally or inspect an exported completion without submitting a prompt to any provider.

[![Source document and Recorded completion feed Check grounding. Output and review paths show Cited answer and Unsupported text.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 50` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · The adapter uses recorded text. It never calls a hosted model.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 50 --out report-50
python portfolio.py 50 --exception --out review-50
python portfolio.py 50 --input projects/50-foundry-client/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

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

The normal run should return `ready` and the following result.

```json
{
  "deployment": "local-summary",
  "messages": 2,
  "output_cap": 16,
  "answer": "Leave requests require manager approval."
}
```

Change `mode`, `completion` as shown in the exception file. Expect `review` with these findings.

```json
[
  "Unsupported, truncated or oversized completion"
]
```

Run `python -m unittest discover -s tests_local -k test_50` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
