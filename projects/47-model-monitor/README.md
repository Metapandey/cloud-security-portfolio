# 47 · AI security monitoring and incident response

Monitor aggregated gateway logs by model and time bucket. Produce incident tickets for sustained policy violations, using only counters.

[![Gateway counters and Rate threshold feed Aggregate windows. Output and review paths show Model error rate and Incident ticket.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 47` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Batch counters cannot explain the content or cause of individual errors.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 47 --out report-47
python portfolio.py 47 --exception --out review-47
python portfolio.py 47 --input projects/47-model-monitor/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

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

The normal run should return `ready` and the following result.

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

Change `events` as shown in the exception file. Expect `review` with these findings.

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

Run `python -m unittest discover -s tests_local -k test_47` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
