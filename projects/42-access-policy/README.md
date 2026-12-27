# 42 · Zero Trust network access

Evaluate session requests against a per-service access policy. Return a decision, reason codes and a bounded expiry for each request.

```mermaid
flowchart LR
    A["Identity claims"] --> B["Device and scope policy"] --> C["Session decisions"]
```

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 42 --out report-42
python portfolio.py 42 --exception --out review-42
python portfolio.py 42 --input projects/42-access-policy/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Time units are minutes. Unknown services deny by default. Feed only verified claim exports. The evaluator does not authenticate a user or issue a token.

| Field | Type | Example or record fields |
|---|---|---|
| `now` | Integer | `180` |
| `apps` | Array | id, groups, ttl |
| `requests` | Array | id, app, groups, mfa, compliant, expires |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "r1": {
    "allow": true,
    "reasons": [],
    "expires": 200
  }
}
```

Change `requests` as shown in the exception file. Expect `review` with these findings.

```json
[
  "r2"
]
```

Run `python -m unittest discover -s tests_local -k test_42` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
