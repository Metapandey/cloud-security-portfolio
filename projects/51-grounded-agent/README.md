# 51 · RAG and agent applications

Retrieve relevant passages from permitted records and construct a source-linked extractive answer. Withhold unrelated or out-of-scope content.

[![Passage index and Group membership feed Rank allowed text. Output and review paths show Quoted passage and No visible support.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 51` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · The caller supplies trusted groups. Production identity binding is external.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 51 --out report-51
python portfolio.py 51 --exception --out review-51
python portfolio.py 51 --input projects/51-grounded-agent/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

The local agent uses extractive generation. Scores and vocabulary are built only after access filtering. Treat the supplied ACL as trusted configuration. No cloud vector database is needed.

| Field | Type | Example or record fields |
|---|---|---|
| `groups` | Array | Values |
| `documents` | Array | id, groups, text |
| `question` | Text | `Who approves leave requests?` |
| `limit` | Integer | `3` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "answer": "Leave requests require manager approval. [leave]",
  "sources": [
    "leave"
  ]
}
```

**Exception result** · `review` after changing `question` in the sample.

```json
[
  "No authorized supporting passage"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_51`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
