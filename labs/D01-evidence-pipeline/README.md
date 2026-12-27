# D01 · Compliance evidence pipeline

Group evidence freshness and exception status across multiple framework mappings. Track aging records and assign remediation owners.

[![Control catalog and Dated artifacts feed Check freshness. Output and review paths show Framework summary and Stale evidence.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py D01` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Mapped controls require independent assessment before attestation.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py D01 --out report-D01
python portfolio.py D01 --exception --out review-D01
python portfolio.py D01 --input labs/D01-evidence-pipeline/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

An active exception changes escalation timing only. It never marks a control conforming. A failed observation wins a same-day tie. Reference labels describe selected review themes.

| Field | Type | Example or record fields |
|---|---|---|
| `today` | Text | `2026-02-02` |
| `controls` | Array | id, owner, references, ttl, exception_end |
| `evidence` | Array | id, control, captured, passed |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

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

Change `today` as shown in the exception file. Expect `review` with these findings.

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

Run `python -m unittest discover -s tests_local -k test_D01` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[SOC 2](https://www.aicpa-cima.com/topic/audit-assurance/audit-and-assurance-greater-than-soc-2) / [ISO 27001](https://www.iso.org/standard/27001) / [NIST SP 800-53](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) / [CSA CCM](https://cloudsecurityalliance.org/research/cloud-controls-matrix) / [HIPAA](https://www.hhs.gov/hipaa/for-professionals/security/index.html)

**Review owner** · Control owner

**Evidence** · Dated evidence index

**Escalation** · Collect fresh evidence, assign an owner and send the exception for review.
