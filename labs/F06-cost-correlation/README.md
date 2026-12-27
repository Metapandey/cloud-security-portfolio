# F06 · Spend and identity correlation

Join spending deviations with identity events in the same subscription and time window. Preserve unpaired anomalies for cost review.

[![Identity signals and Unusual charges feed Join time windows. Output and review paths show Linked signals and Analyst triage.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py F06` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Events close in time do not establish who caused a charge.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py F06 --out report-F06
python portfolio.py F06 --exception --out review-F06
python portfolio.py F06 --input labs/F06-cost-correlation/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Use comparable billing windows. Negative control events in other subscriptions never match. A correlated alert is an investigation lead, not proof of compromise.

| Field | Type | Example or record fields |
|---|---|---|
| `minutes` | Integer | `15` |
| `signals` | Array | id, scope, minute, signal |
| `charges` | Array | id, scope, minute, cents, history |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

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

Change `signals` as shown in the exception file. Expect `review` with these findings.

```json
[
  "bill"
]
```

Run `python -m unittest discover -s tests_local -k test_F06` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[MITRE ATT&CK](https://attack.mitre.org/) / [FinOps Framework](https://www.finops.org/framework/)

**Review owner** · SOC analyst

**Evidence** · Paired alert timestamps

**Escalation** · Check the change calendar and route the paired records to an analyst.
