# 51 · RAG and agent applications

Retrieve relevant passages from permitted records and construct a source-linked extractive answer. Withhold unrelated or out-of-scope content.

[![Passage index and Group membership feed Rank allowed text. Output and review paths show Quoted passage and No visible support.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 51` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · The caller supplies trusted groups. Production identity binding is external.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 51 --out report-51
python portfolio.py 51 --exception --out review-51
python portfolio.py 51 --input projects/51-grounded-agent/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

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

The normal run should return `ready` and the following result.

```json
{
  "answer": "Leave requests require manager approval. [leave]",
  "sources": [
    "leave"
  ]
}
```

Change `question` as shown in the exception file. Expect `review` with these findings.

```json
[
  "No authorized supporting passage"
]
```

Run `python -m unittest discover -s tests_local -k test_51` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
