# I01 · Incident response workflow

Reconcile an incident queue with custody records, containment authority and recovery times. Prepare per-case review actions and aggregate response metrics.

[![Case chronology and Custody records feed Check approvals. Output and review paths show Recovery metrics and Custody gap.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py I01` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Use separate custodians and verify actual collection records.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py I01 --out report-I01
python portfolio.py I01 --exception --out review-I01
python portfolio.py I01 --input labs/I01-response-desk/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Use common minute offsets. Cases with invalid custody or chronology stay out of the averages. Project 38 provides the single-case transition trace.

| Field | Type | Example or record fields |
|---|---|---|
| `cases` | Array | id, owner, lead, start, preserved, approved, contained, restored, review, artifacts |
| `custody` | Array | id, case, collector, recipient, time |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "accepted": 1,
  "mean_containment": 8,
  "mean_recovery": 24,
  "remediation": {}
}
```

Change `cases` as shown in the exception file. Expect `review` with these findings.

```json
[
  "inc"
]
```

Run `python -m unittest discover -s tests_local -k test_I01` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[MITRE ATT&CK](https://attack.mitre.org/) / [MITRE D3FEND](https://d3fend.mitre.org/) / [NIST CSF 2.0](https://www.nist.gov/cyberframework) / [CIS Controls](https://www.cisecurity.org/controls)

**Review owner** · Incident commander

**Evidence** · Case history and custody log

**Escalation** · Keep the case open, preserve event references and obtain approval before containment.
