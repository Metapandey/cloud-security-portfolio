# F02 · AI token budgets

Price usage per team and model using separate input and output rates. Include failed tasks in spend, forecast the full period and calculate cost per successful task.

[![Token counters and Model price sheet feed Forecast by team. Output and review paths show Period forecast and Budget exceeded.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py F02` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · A linear forecast assumes comparable usage for the rest of the period.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py F02 --out report-F02
python portfolio.py F02 --exception --out review-F02
python portfolio.py F02 --input labs/F02-token-ledger/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Rates are cents per million tokens. Forecasts round up to whole cents only at the budget boundary. Counter records contain no prompt text.

| Field | Type | Example or record fields |
|---|---|---|
| `days` | Integer | `10` |
| `period` | Integer | `30` |
| `usage` | Array | id, team, model, input, output, completed |
| `rates` | Array | model, input_per_million, output_per_million |
| `budgets` | Array | team, cents |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "teams": {
    "law": {
      "spent_microcents": 2600000,
      "forecast_cents": 8,
      "remaining_cents": 2,
      "successful": 1,
      "microcents_per_success": 2600000
    }
  },
  "model_microcents": {
    "s": 2600000
  }
}
```

Change `budgets` as shown in the exception file. Expect `review` with these findings.

```json
[
  "law"
]
```

Run `python -m unittest discover -s tests_local -k test_F02` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[FinOps Framework](https://www.finops.org/framework/) / [ISO 42001](https://www.iso.org/standard/42001) / [MITRE ATLAS](https://atlas.mitre.org/)

**Review owner** · FinOps lead

**Evidence** · Usage export and rate history

**Escalation** · Redact prompt bodies, alert the team owner and reduce the output allowance.
