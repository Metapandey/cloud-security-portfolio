# 37 · Audit and compliance evidence

Match an evidence manifest to a control register. Reject stale or unreviewed evidence and export a control-by-control reviewer pack.

[![Required controls and Dated evidence feed Match evidence. Output and review paths show Coverage summary and Rejected evidence.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 37` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Verify artifact origin and reviewer independence separately.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 37 --out report-37
python portfolio.py 37 --exception --out review-37
python portfolio.py 37 --input projects/37-audit-pack/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `index.json`. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Use artifact references only. An independent reviewer and at least one current reference are required per control. Keep underlying material in the authorized store. This pack does not establish compliance.

| Field | Type | Example or record fields |
|---|---|---|
| `today` | Text | `2026-04-01` |
| `controls` | Array | id, owner, ttl |
| `evidence` | Array | id, control, captured, reviewer |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "coverage_pct": 100.0,
  "collect": {},
  "rejected": []
}
```

Change `today` as shown in the exception file. Expect `review` with these findings.

```json
[
  "AC1"
]
```

Run `python -m unittest discover -s tests_local -k test_37` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
