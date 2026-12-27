# 54 · Cloud security misconfiguration detector

Compare an approved rule set with a supplied change export. Prepare an unsent review email and a rollback manifest when a protected port departs from its approved policy.

[![Approved snapshot and Current snapshot feed Compare properties. Output and review paths show Change record and Protected setting.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 54` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · The report proposes review only. Apply changes through normal approval.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 54 --out report-54
python portfolio.py 54 --exception --out review-54
python portfolio.py 54 --input projects/54-configuration-watch/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `review.eml`, `rollback.json`. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Use normalized, approved design records. Null expected means the new rule was absent. A reviewer must verify the previous policy is still valid. The draft has no recipients and no command is executed.

| Field | Type | Example or record fields |
|---|---|---|
| `baseline` | Array | id, source, port, action |
| `current` | Array | id, source, port, action |
| `protected` | Array | Values |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "changes": 0
}
```

Change `current` as shown in the exception file. Expect `review` with these findings.

```json
[
  "admin"
]
```

Run `python -m unittest discover -s tests_local -k test_54` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
