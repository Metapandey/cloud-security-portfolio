# 54 · Cloud security misconfiguration detector

Compare an approved rule set with a supplied change export. Prepare an unsent review email and a rollback manifest when a protected port departs from its approved policy.

[![Approved snapshot and Current snapshot feed Compare properties. Output and review paths show Change record and Protected setting.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 54` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · The report proposes review only. Apply changes through normal approval.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 54 --out report-54
python portfolio.py 54 --exception --out review-54
python portfolio.py 54 --input projects/54-configuration-watch/sample.json
```

Each new output directory contains `report.html` and `result.json`. Additional files for one or both runs include `review.eml`, `rollback.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use normalized, approved design records. Null expected means the new rule was absent. A reviewer must verify the previous policy is still valid. The draft has no recipients and no command is executed.

| Field | Type | Example or record fields |
|---|---|---|
| `baseline` | Array | id, source, port, action |
| `current` | Array | id, source, port, action |
| `protected` | Array | Values |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "changes": 0
}
```

**Exception result** · `review` after changing `current` in the sample.

```json
[
  "admin"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_54`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
