# 53 · Three-tier service desk

Load work items into SQLite, query workload totals through a service layer and serve the dashboard and JSON API on loopback. Export a standalone dashboard or package it for an offline container.

[![Ticket sample and Team limits feed Aggregate in SQLite. Output and review paths show Team dashboard and Backlog over limit.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 53` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · The database lives in memory and the optional viewer binds to loopback.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 53 --out report-53
python portfolio.py 53 --exception --out review-53
python portfolio.py 53 --input projects/53-service-desk/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `index.html`, `tickets.json`. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Start `python desk_server.py` and visit http://127.0.0.1:8765/ or /api/teams. Optionally pass a local input file. Restart to refresh the in-memory database. The service is read-only. For an isolated batch build run `docker build -f projects/53-service-desk/Dockerfile -t localdesk .` and `docker run --rm --network none --read-only localdesk`. The image uses a public Python base. From modules/local run `terraform init -backend=false` then `terraform test`. This module checks the local deployment contract with the built-in provider and creates no hosted service.

| Field | Type | Example or record fields |
|---|---|---|
| `tickets` | Array | id, team, status |
| `limit` | Integer | `2` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
[
  {
    "team": "finance",
    "total": 1,
    "pending": 1
  },
  {
    "team": "legal",
    "total": 1,
    "pending": 0
  }
]
```

Change `limit` as shown in the exception file. Expect `review` with these findings.

```json
[
  "finance"
]
```

Run `python -m unittest discover -s tests_local -k test_53` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
