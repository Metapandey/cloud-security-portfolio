# 34 · Threat hunting and detection engineering

Correlate pre-labelled identity observations and access changes by subject. Evaluate the rule against analyst labels and report precision and recall.

[![Labeled observations and Correlation window feed Join events. Output and review paths show Precision and recall and Missed observation.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 34` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Recheck results against an independent labeled sample to avoid overfitting.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 34 --out report-34
python portfolio.py 34 --exception --out review-34
python portfolio.py 34 --input projects/34-detection-engineering/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Review each mismatched alias. Use a labelled replay set with at least one positive subject. Minutes use a common origin. Matching events at the same time follow file order. A clean run means agreement with labels, even when alerts exist.

| Field | Type | Example or record fields |
|---|---|---|
| `minutes` | Integer | `15` |
| `events` | Array | user, minute, type |
| `labels` | Array | Values |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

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

Change `minutes` as shown in the exception file. Expect `review` with these findings.

```json
[
  "u1"
]
```

Run `python -m unittest discover -s tests_local -k test_34` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
