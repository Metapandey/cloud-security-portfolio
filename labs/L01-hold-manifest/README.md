# L01 · eDiscovery and legal hold

Build a matter preservation manifest across custodians and source types. Identify missing repositories and distinguish unconfirmed holds from missing coverage.

[![Custodian list and Source register feed Verify hold coverage. Output and review paths show Preserved sources and Unconfirmed hold.](architecture.svg)](architecture.svg)

Run `python walkthrough.py L01` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Counsel must confirm the scope and preservation acknowledgement.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py L01 --out report-L01
python portfolio.py L01 --exception --out review-L01
python portfolio.py L01 --input labs/L01-hold-manifest/sample.json
```

Each new output directory contains `report.html` and `result.json`. Additional files for one or both runs include `preservation.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Scope the inventory to a single matter. A manifest records confirmations only. Counsel must authorize hold creation and release in the system of record.

| Field | Type | Example or record fields |
|---|---|---|
| `matter` | Text | `case-1` |
| `custodians` | Array | Values |
| `types` | Array | Values |
| `sources` | Array | id, custodian, type, held |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "matter": "case-1",
  "protected": [
    "m1",
    "s1"
  ],
  "unconfirmed": [],
  "missing": []
}
```

**Exception result** · `review` after changing `custodians` in the sample.

```json
[
  [
    "B",
    "mail"
  ],
  [
    "B",
    "site"
  ]
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_L01`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[ISO 27001](https://www.iso.org/standard/27001) / [SOC 2](https://www.aicpa-cima.com/topic/audit-assurance/audit-and-assurance-greater-than-soc-2)

**Review owner** · Discovery manager

**Evidence** · Hold confirmation register

**Escalation** · Pause disposal and reconcile missing custodians and sites with counsel.
