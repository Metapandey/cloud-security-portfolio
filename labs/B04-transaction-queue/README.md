# B04 · Transaction fraud triage

Process transaction batches and group high-velocity activity into one analyst case per account, with the peak window and supporting order references.

[![Transfer events and Velocity limits feed Group by account. Output and review paths show Case register and Threshold reached.](architecture.svg)](architecture.svg)

Run `python walkthrough.py B04` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Use analyst adjudication before making a customer decision.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py B04 --out report-B04
python portfolio.py B04 --exception --out review-B04
python portfolio.py B04 --input labs/B04-transaction-queue/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use aliases and one currency. The window includes both end points. Route alerts to human reviewers. There is no automatic account action.

| Field | Type | Example or record fields |
|---|---|---|
| `transactions` | Array | id, account, minute, cents |
| `minutes` | Integer | `5` |
| `minimum` | Integer | `3` |
| `limit_cents` | Integer | `100000` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "processed": 3,
  "cases": {}
}
```

**Exception result** · `review` after changing `transactions` in the sample.

```json
[
  "a"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_B04`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[NIST CSF 2.0](https://www.nist.gov/cyberframework) / [OWASP API Top 10](https://owasp.org/www-project-api-security/)

**Review owner** · Fraud analyst

**Evidence** · Window totals and case ID

**Escalation** · Refer unusual activity for review and record the disposition before any account action.
