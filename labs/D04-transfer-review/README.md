# D04 · Insider risk review

Aggregate sensitive file transfers by pseudonymous subject and day. Route high-volume unmanaged activity for independent review without reproducing document content.

[![Aliased transfers and Volume threshold feed Group by day. Output and review paths show Aggregate counts and Independent review.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py D04` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Volume alone cannot establish intent. Keep actor identities restricted.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py D04 --out report-D04
python portfolio.py D04 --exception --out review-D04
python portfolio.py D04 --input labs/D04-transfer-review/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

This counts transfers, not unique files. Do not infer intent or take employment action from a threshold crossing. Restrict case files to authorized reviewers.

| Field | Type | Example or record fields |
|---|---|---|
| `transfers` | Array | id, alias, day, files, managed, sensitive |
| `threshold` | Integer | `50` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "eligible_batches": 1,
  "total_files": 35
}
```

Change `transfers` as shown in the exception file. Expect `review` with these findings.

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

Run `python -m unittest discover -s tests_local -k test_D04` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[MITRE ATT&CK](https://attack.mitre.org/) / [ISO 27001](https://www.iso.org/standard/27001)

**Review owner** · Privacy reviewer

**Evidence** · Pseudonymous transfer summary

**Escalation** · Restrict the export and obtain an authorized review before attributing intent.
