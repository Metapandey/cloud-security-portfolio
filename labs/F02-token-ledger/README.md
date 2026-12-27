# F02 · AI token budgets

Price usage per team and model using separate input and output rates. Include failed tasks in spend, forecast the full period and calculate cost per successful task.

[![Token counters and Model price sheet feed Forecast by team. Output and review paths show Period forecast and Budget exceeded.](architecture.svg)](architecture.svg)

Run `python walkthrough.py F02` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · A linear forecast assumes comparable usage for the rest of the period.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py F02 --out report-F02
python portfolio.py F02 --exception --out review-F02
python portfolio.py F02 --input labs/F02-token-ledger/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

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

**Sample result** · `ready`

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

**Exception result** · `review` after changing `budgets` in the sample.

```json
[
  "law"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_F02`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[FinOps Framework](https://www.finops.org/framework/) / [ISO 42001](https://www.iso.org/standard/42001) / [MITRE ATLAS](https://atlas.mitre.org/)

**Review owner** · FinOps lead

**Evidence** · Usage export and rate history

**Escalation** · Redact prompt bodies, alert the team owner and reduce the output allowance.
