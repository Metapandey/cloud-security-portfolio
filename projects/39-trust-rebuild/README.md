# 39 · Post-breach response and Zero Trust rebuild

Order recovery work by dependency, independent sign-off and revalidation. Prevent a downstream service from returning before its trust dependencies.

[![Recovery tasks and Trust dependencies feed Order release waves. Output and review paths show Ready tasks and Blocked dependencies.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 39` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Validate signed approvals and clean recovery media separately.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 39 --out report-39
python portfolio.py 39 --exception --out review-39
python portfolio.py 39 --input projects/39-trust-rebuild/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Cycles and failed validation both stop dependent releases. Confirm recovery in isolation first. Do not reconnect services based solely on this plan.

| Field | Type | Example or record fields |
|---|---|---|
| `tasks` | Array | id, needs, tested, builder, reviewer |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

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

Change `tasks` as shown in the exception file. Expect `review` with these findings.

```json
[
  "identity",
  "ledger"
]
```

Run `python -m unittest discover -s tests_local -k test_39` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
