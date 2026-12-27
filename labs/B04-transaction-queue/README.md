# B04 · Transaction fraud triage

Process transaction batches and group high-velocity activity into one analyst case per account, with the peak window and supporting order references.

[![Transfer events and Velocity limits feed Group by account. Output and review paths show Case register and Threshold reached.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py B04` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Use analyst adjudication before making a customer decision.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py B04 --out report-B04
python portfolio.py B04 --exception --out review-B04
python portfolio.py B04 --input labs/B04-transaction-queue/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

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

The normal run should return `ready` and the following result.

```json
{
  "processed": 3,
  "cases": {}
}
```

Change `transactions` as shown in the exception file. Expect `review` with these findings.

```json
[
  "a"
]
```

Run `python -m unittest discover -s tests_local -k test_B04` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[NIST CSF 2.0](https://www.nist.gov/cyberframework) / [OWASP API Top 10](https://owasp.org/www-project-api-security/)

**Review owner** · Fraud analyst

**Evidence** · Window totals and case ID

**Escalation** · Refer unusual activity for review and record the disposition before any account action.
