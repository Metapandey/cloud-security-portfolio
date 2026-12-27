# 42 · Zero Trust network access

Evaluate session requests against a per-service access policy. Return a decision, reason codes and a bounded expiry for each request.

[![Application catalog and Session claims feed Check device scope. Output and review paths show Session decisions and Denied session.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 42` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · The sample consumes supplied claims and does not authenticate a user.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 42 --out report-42
python portfolio.py 42 --exception --out review-42
python portfolio.py 42 --input projects/42-access-policy/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Time units are minutes. Unknown services deny by default. Feed only verified claim exports. The evaluator does not authenticate a user or issue a token.

| Field | Type | Example or record fields |
|---|---|---|
| `now` | Integer | `180` |
| `apps` | Array | id, groups, ttl |
| `requests` | Array | id, app, groups, mfa, compliant, expires |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "r1": {
    "allow": true,
    "reasons": [],
    "expires": 200
  }
}
```

**Exception result** · `review` after changing `requests` in the sample.

```json
[
  "r2"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_42`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
