# 47 · AI security monitoring and incident response

Monitor aggregated gateway logs by model and time bucket. Produce incident tickets for sustained policy violations, using only counters.

[![Gateway counters and Rate threshold feed Aggregate windows. Output and review paths show Model error rate and Incident ticket.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 47` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Batch counters cannot explain the content or cause of individual errors.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 47 --out report-47
python portfolio.py 47 --exception --out review-47
python portfolio.py 47 --input projects/47-model-monitor/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use non-overlapping gateway batches and a common minute epoch. Windows are fixed, not sliding. Retain request IDs in your authorized incident store.

| Field | Type | Example or record fields |
|---|---|---|
| `events` | Array | id, model, minute, blocked, total |
| `window` | Integer | `5` |
| `threshold_pct` | Integer | `5` |
| `minimum` | Integer | `100` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
[
  {
    "model": "v1",
    "start": 0,
    "requests": 200,
    "rate_pct": 1.5
  }
]
```

**Exception result** · `review` after changing `events` in the sample.

```json
[
  {
    "model": "v1",
    "start": 0,
    "requests": 200,
    "rate_pct": 6.5,
    "action": "Pause expansion and review deployment change"
  }
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_47`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
