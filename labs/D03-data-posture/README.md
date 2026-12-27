# D03 · Data security posture

Rank data stores by classification, reach, encryption and sharing. Build an owner-level remediation backlog with a reason for every score.

[![Store inventory and Risk weights feed Rank exposure. Output and review paths show Owner priorities and Exposure backlog.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py D03` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Confirm the inventory includes replicas, exports and backups.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py D03 --out report-D03
python portfolio.py D03 --exception --out review-D03
python portfolio.py D03 --input labs/D03-data-posture/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

This is a local prioritization rubric. It does not inspect storage contents. Validate labels and actual access with the owner before closing a ticket.

| Field | Type | Example or record fields |
|---|---|---|
| `stores` | Array | id, owner, classification, audience, encrypted, public |
| `threshold` | Integer | `10` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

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

Change `stores` as shown in the exception file. Expect `review` with these findings.

```json
[
  "ops"
]
```

Run `python -m unittest discover -s tests_local -k test_D03` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[HIPAA](https://www.hhs.gov/hipaa/for-professionals/security/index.html) / [Microsoft Cloud Security Benchmark](https://learn.microsoft.com/en-us/security/benchmark/azure/overview) / [CIS Benchmarks](https://www.cisecurity.org/benchmark/azure)

**Review owner** · Data steward

**Evidence** · Exposure inventory

**Escalation** · Restrict sharing and confirm classification with the data owner.
