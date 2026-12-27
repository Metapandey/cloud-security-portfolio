# 39 · Post-breach response and Zero Trust rebuild

Order recovery work by dependency, independent sign-off and revalidation. Prevent a downstream service from returning before its trust dependencies.

[![Recovery tasks and Trust dependencies feed Order release waves. Output and review paths show Ready tasks and Blocked dependencies.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 39` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Validate signed approvals and clean recovery media separately.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 39 --out report-39
python portfolio.py 39 --exception --out review-39
python portfolio.py 39 --input projects/39-trust-rebuild/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Cycles and failed validation both stop dependent releases. Confirm recovery in isolation first. Do not reconnect services based solely on this plan.

| Field | Type | Example or record fields |
|---|---|---|
| `tasks` | Array | id, needs, tested, builder, reviewer |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "waves": [
    [
      "identity"
    ],
    [
      "ledger"
    ]
  ],
  "hold": {}
}
```

**Exception result** · `review` after changing `tasks` in the sample.

```json
[
  "identity",
  "ledger"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_39`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
