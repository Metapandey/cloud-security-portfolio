# L01 · eDiscovery and legal hold

Build a matter preservation manifest across custodians and source types. Identify missing repositories and distinguish unconfirmed holds from missing coverage.

[![Custodian list and Source register feed Verify hold coverage. Output and review paths show Preserved sources and Unconfirmed hold.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py L01` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Counsel must confirm the scope and preservation acknowledgement.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py L01 --out report-L01
python portfolio.py L01 --exception --out review-L01
python portfolio.py L01 --input labs/L01-hold-manifest/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `preservation.json`. Output destinations must be new. Keep real data outside the checkout.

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

The normal run should return `ready` and the following result.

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

Change `custodians` as shown in the exception file. Expect `review` with these findings.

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

Run `python -m unittest discover -s tests_local -k test_L01` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[ISO 27001](https://www.iso.org/standard/27001) / [SOC 2](https://www.aicpa-cima.com/topic/audit-assurance/audit-and-assurance-greater-than-soc-2)

**Review owner** · Discovery manager

**Evidence** · Hold confirmation register

**Escalation** · Pause disposal and reconcile missing custodians and sites with counsel.
