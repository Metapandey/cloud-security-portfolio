# D03 · Data security posture

Rank data stores by classification, reach, encryption and sharing. Build an owner-level remediation backlog with a reason for every score.

[![Store inventory and Risk weights feed Rank exposure. Output and review paths show Owner priorities and Exposure backlog.](architecture.svg)](architecture.svg)

Run `python walkthrough.py D03` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Confirm the inventory includes replicas, exports and backups.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py D03 --out report-D03
python portfolio.py D03 --exception --out review-D03
python portfolio.py D03 --input labs/D03-data-posture/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

This is a local prioritization rubric. It does not inspect storage contents. Validate labels and actual access with the owner before closing a ticket.

| Field | Type | Example or record fields |
|---|---|---|
| `stores` | Array | id, owner, classification, audience, encrypted, public |
| `threshold` | Integer | `10` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "ranking": [
    {
      "id": "s1",
      "score": 4,
      "owner": "ops",
      "factors": {
        "sensitivity": 4,
        "reach": 0,
        "public_access": 0,
        "plaintext": 0
      }
    }
  ],
  "backlog": {}
}
```

**Exception result** · `review` after changing `stores` in the sample.

```json
[
  "ops"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_D03`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[HIPAA](https://www.hhs.gov/hipaa/for-professionals/security/index.html) / [Microsoft Cloud Security Benchmark](https://learn.microsoft.com/en-us/security/benchmark/azure/overview) / [CIS Benchmarks](https://www.cisecurity.org/benchmark/azure)

**Review owner** · Data steward

**Evidence** · Exposure inventory

**Escalation** · Restrict sharing and confirm classification with the data owner.
