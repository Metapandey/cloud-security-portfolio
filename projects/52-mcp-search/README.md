# 52 · Permission-aware MCP search agent

Run a local MCP stdio server with a single read-only search tool. Scope the index to groups chosen at process startup. Clients cannot supply paths, permissions or tool definitions.

[![Startup document set and Allowed groups feed Filter before ranking. Output and review paths show Read-only results and No visible match.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 52` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Use one process per principal. Restart when permissions change.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 52 --out report-52
python portfolio.py 52 --exception --out review-52
python portfolio.py 52 --input projects/52-mcp-search/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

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

The normal run should return `ready` and the following result.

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

Change `groups` as shown in the exception file. Expect `review` with these findings.

```json
[
  "No visible results"
]
```

Run `python -m unittest discover -s tests_local -k test_52` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
