# 37 · Audit and compliance evidence

Match an evidence manifest to a control register. Reject stale or unreviewed evidence and export a control-by-control reviewer pack.

[![Required controls and Dated evidence feed Match evidence. Output and review paths show Coverage summary and Rejected evidence.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 37` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Verify artifact origin and reviewer independence separately.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 37 --out report-37
python portfolio.py 37 --exception --out review-37
python portfolio.py 37 --input projects/37-audit-pack/sample.json
```

Each new output directory contains `report.html` and `result.json`. Additional files for one or both runs include `index.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use artifact references only. An independent reviewer and at least one current reference are required per control. Keep underlying material in the authorized store. This pack does not establish compliance.

| Field | Type | Example or record fields |
|---|---|---|
| `today` | Text | `2026-04-01` |
| `controls` | Array | id, owner, ttl |
| `evidence` | Array | id, control, captured, reviewer |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "coverage_pct": 100.0,
  "collect": {},
  "rejected": []
}
```

**Exception result** · `review` after changing `today` in the sample.

```json
[
  "AC1"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_37`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
