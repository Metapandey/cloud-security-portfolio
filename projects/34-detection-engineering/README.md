# 34 · Threat hunting and detection engineering

Correlate pre-labelled identity observations and access changes by subject. Evaluate the rule against analyst labels and report precision and recall.

[![Labeled observations and Correlation window feed Join events. Output and review paths show Precision and recall and Missed observation.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 34` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Recheck results against an independent labeled sample to avoid overfitting.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 34 --out report-34
python portfolio.py 34 --exception --out review-34
python portfolio.py 34 --input projects/34-detection-engineering/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Review each mismatched alias. Use a labelled replay set with at least one positive subject. Minutes use a common origin. Matching events at the same time follow file order. A clean run means agreement with labels, even when alerts exist.

| Field | Type | Example or record fields |
|---|---|---|
| `minutes` | Integer | `15` |
| `events` | Array | user, minute, type |
| `labels` | Array | Values |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "alerts": {
    "u1": [
      0,
      7
    ]
  },
  "precision": 1.0,
  "recall": 1.0,
  "missed": [],
  "false_alerts": []
}
```

**Exception result** · `review` after changing `minutes` in the sample.

```json
[
  "u1"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_34`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
