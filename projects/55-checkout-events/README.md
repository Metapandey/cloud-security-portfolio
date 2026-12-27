# 55 · Serverless checkout fraud and anomaly detector

Process an event stream through a stateless batch handler. Deduplicate retries, reconcile order totals and route suspicious checkout bursts to review.

[![Order journal and Velocity window feed Suppress retries. Output and review paths show Settled totals and Threshold exceeded.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 55` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · A flagged payment requires human review. No payment processor is connected.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 55 --out report-55
python portfolio.py 55 --exception --out review-55
python portfolio.py 55 --input projects/55-checkout-events/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use one currency and a full time window per batch. A live event binding would require durable idempotency across batches. No transaction is approved, declined or sent.

| Field | Type | Example or record fields |
|---|---|---|
| `orders` | Array | id, account, minute, cents |
| `minutes` | Integer | `10` |
| `limit_cents` | Integer | `12000` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "processed": 2,
  "retries": 0,
  "total_cents": 11000
}
```

**Exception result** · `review` after changing `limit_cents` in the sample.

```json
[
  {
    "order": "q2",
    "total_cents": 11000,
    "volume": 2
  }
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_55`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
