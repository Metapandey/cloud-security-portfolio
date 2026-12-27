# D01 · Compliance evidence pipeline

Group evidence freshness and exception status across multiple framework mappings. Track aging records and assign remediation owners.

[![Control catalog and Dated artifacts feed Check freshness. Output and review paths show Framework summary and Stale evidence.](architecture.svg)](architecture.svg)

Run `python walkthrough.py D01` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Mapped controls require independent assessment before attestation.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py D01 --out report-D01
python portfolio.py D01 --exception --out review-D01
python portfolio.py D01 --input labs/D01-evidence-pipeline/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

An active exception changes escalation timing only. It never marks a control conforming. A failed observation wins a same-day tie. Reference labels describe selected review themes.

| Field | Type | Example or record fields |
|---|---|---|
| `today` | Text | `2026-02-02` |
| `controls` | Array | id, owner, references, ttl, exception_end |
| `evidence` | Array | id, control, captured, passed |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "ISO 27001": {
    "access": "current"
  },
  "SOC 2": {
    "access": "current"
  }
}
```

**Exception result** · `review` after changing `today` in the sample.

```json
[
  {
    "control": "access",
    "owner": "IT",
    "reason": "stale",
    "action": "escalate",
    "deadline": "2026-02-01"
  }
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_D01`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[SOC 2](https://www.aicpa-cima.com/topic/audit-assurance/audit-and-assurance-greater-than-soc-2) / [ISO 27001](https://www.iso.org/standard/27001) / [NIST SP 800-53](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) / [CSA CCM](https://cloudsecurityalliance.org/research/cloud-controls-matrix) / [HIPAA](https://www.hhs.gov/hipaa/for-professionals/security/index.html)

**Review owner** · Control owner

**Evidence** · Dated evidence index

**Escalation** · Collect fresh evidence, assign an owner and send the exception for review.
