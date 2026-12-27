# 52 · Permission-aware MCP search agent

Run a local MCP stdio server with a single read-only search tool. Scope the index to groups chosen at process startup. Clients cannot supply paths, permissions or tool definitions.

[![Startup document set and Allowed groups feed Filter before ranking. Output and review paths show Read-only results and No visible match.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 52` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Use one process per principal. Restart when permissions change.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 52 --out report-52
python portfolio.py 52 --exception --out review-52
python portfolio.py 52 --input projects/52-mcp-search/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Run `python search_server.py projects/52-mcp-search/sample.json` from the root. Use a dedicated process for each principal. The startup file is trusted and must be protected from edits by clients. Restart after ACL updates. The stdio server implements the 2025-06-18 initialize, tools/list and tools/call flow for search, plus ping. Only query is accepted. See the integration test for an executable handshake.

| Field | Type | Example or record fields |
|---|---|---|
| `groups` | Array | Values |
| `documents` | Array | id, groups, text |
| `question` | Text | `Leave` |
| `limit` | Integer | `2` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "hits": [
    {
      "id": "leave",
      "quote": "Leave requests require manager approval.",
      "score": 0.49131
    }
  ]
}
```

**Exception result** · `review` after changing `groups` in the sample.

```json
[
  "No visible results"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_52`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
