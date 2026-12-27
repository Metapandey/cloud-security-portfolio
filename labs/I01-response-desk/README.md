# I01 · Incident response workflow

Reconcile an incident queue with custody records, containment authority and recovery times. Prepare per-case review actions and aggregate response metrics.

[![Case chronology and Custody records feed Check approvals. Output and review paths show Recovery metrics and Custody gap.](architecture.svg)](architecture.svg)

Run `python walkthrough.py I01` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Use separate custodians and verify actual collection records.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py I01 --out report-I01
python portfolio.py I01 --exception --out review-I01
python portfolio.py I01 --input labs/I01-response-desk/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use common minute offsets. Cases with invalid custody or chronology stay out of the averages. Project 38 provides the single-case transition trace.

| Field | Type | Example or record fields |
|---|---|---|
| `cases` | Array | id, owner, lead, start, preserved, approved, contained, restored, review, artifacts |
| `custody` | Array | id, case, collector, recipient, time |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "accepted": 1,
  "mean_containment": 8,
  "mean_recovery": 24,
  "remediation": {}
}
```

**Exception result** · `review` after changing `cases` in the sample.

```json
[
  "inc"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_I01`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[MITRE ATT&CK](https://attack.mitre.org/) / [MITRE D3FEND](https://d3fend.mitre.org/) / [NIST CSF 2.0](https://www.nist.gov/cyberframework) / [CIS Controls](https://www.cisecurity.org/controls)

**Review owner** · Incident commander

**Evidence** · Case history and custody log

**Escalation** · Keep the case open, preserve event references and obtain approval before containment.
