# F06 · Spend and identity correlation

Join spending deviations with identity events in the same subscription and time window. Preserve unpaired anomalies for cost review.

[![Identity signals and Unusual charges feed Join time windows. Output and review paths show Linked signals and Analyst triage.](architecture.svg)](architecture.svg)

Run `python walkthrough.py F06` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Events close in time do not establish who caused a charge.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py F06 --out report-F06
python portfolio.py F06 --exception --out review-F06
python portfolio.py F06 --input labs/F06-cost-correlation/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use comparable billing windows. Negative control events in other subscriptions never match. A correlated alert is an investigation lead, not proof of compromise.

| Field | Type | Example or record fields |
|---|---|---|
| `minutes` | Integer | `15` |
| `signals` | Array | id, scope, minute, signal |
| `charges` | Array | id, scope, minute, cents, history |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
[
  {
    "bill": "bill",
    "median_cents": 110,
    "signal_ids": [],
    "owner": "FinOps"
  }
]
```

**Exception result** · `review` after changing `signals` in the sample.

```json
[
  "bill"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_F06`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[MITRE ATT&CK](https://attack.mitre.org/) / [FinOps Framework](https://www.finops.org/framework/)

**Review owner** · SOC analyst

**Evidence** · Paired alert timestamps

**Escalation** · Check the change calendar and route the paired records to an analyst.
