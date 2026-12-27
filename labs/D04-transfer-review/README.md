# D04 · Insider risk review

Aggregate sensitive file transfers by pseudonymous subject and day. Route high-volume unmanaged activity for independent review without reproducing document content.

[![Aliased transfers and Volume threshold feed Group by day. Output and review paths show Aggregate counts and Independent review.](architecture.svg)](architecture.svg)

Run `python walkthrough.py D04` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Volume alone cannot establish intent. Keep actor identities restricted.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py D04 --out report-D04
python portfolio.py D04 --exception --out review-D04
python portfolio.py D04 --input labs/D04-transfer-review/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

This counts transfers, not unique files. Do not infer intent or take employment action from a threshold crossing. Restrict case files to authorized reviewers.

| Field | Type | Example or record fields |
|---|---|---|
| `transfers` | Array | id, alias, day, files, managed, sensitive |
| `threshold` | Integer | `50` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "eligible_batches": 1,
  "total_files": 35
}
```

**Exception result** · `review` after changing `transfers` in the sample.

```json
[
  {
    "alias": "actor7",
    "day": 2,
    "volume": 55,
    "step": "Independent privacy review"
  }
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_D04`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[MITRE ATT&CK](https://attack.mitre.org/) / [ISO 27001](https://www.iso.org/standard/27001)

**Review owner** · Privacy reviewer

**Evidence** · Pseudonymous transfer summary

**Escalation** · Restrict the export and obtain an authorized review before attributing intent.
