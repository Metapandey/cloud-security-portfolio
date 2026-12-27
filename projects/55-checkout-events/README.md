# 55 · Serverless checkout fraud and anomaly detector

Process an event stream through a stateless batch handler. Deduplicate retries, reconcile order totals and route suspicious checkout bursts to review.

[![Order journal and Velocity window feed Suppress retries. Output and review paths show Settled totals and Threshold exceeded.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 55` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · A flagged payment requires human review. No payment processor is connected.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 55 --out report-55
python portfolio.py 55 --exception --out review-55
python portfolio.py 55 --input projects/55-checkout-events/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Use one currency and a full time window per batch. A live event binding would require durable idempotency across batches. No transaction is approved, declined or sent.

| Field | Type | Example or record fields |
|---|---|---|
| `orders` | Array | id, account, minute, cents |
| `minutes` | Integer | `10` |
| `limit_cents` | Integer | `12000` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "processed": 2,
  "retries": 0,
  "total_cents": 11000
}
```

Change `limit_cents` as shown in the exception file. Expect `review` with these findings.

```json
[
  {
    "order": "q2",
    "total_cents": 11000,
    "volume": 2
  }
]
```

Run `python -m unittest discover -s tests_local -k test_55` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
