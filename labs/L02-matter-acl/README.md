# L02 · Confidential matter workspace

Reconcile actual document readers against matter membership. Generate a removal-only correction plan without granting access to anyone.

[![Matter members and Document access feed Compare recipients. Output and review paths show Action summary and Excess access.](architecture.svg)](architecture.svg)

Run `python walkthrough.py L02` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Confirm ethical walls and inherited access with the matter owner.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py L02 --out report-L02
python portfolio.py L02 --exception --out review-L02
python portfolio.py L02 --input labs/L02-matter-acl/sample.json
```

Each new output directory contains `report.html` and `result.json`. Additional files for one or both runs include `removals.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

A missing matter has no permitted readers. Confirm inherited permissions, guest identities and document labels before accepting the proposed removals.

| Field | Type | Example or record fields |
|---|---|---|
| `matters` | Array | id, members |
| `documents` | Array | id, matter, label, readers, anonymous |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "documents": 1,
  "action_count": 0
}
```

**Exception result** · `review` after changing `documents` in the sample.

```json
[
  "memo"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_L02`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[NIST SP 800-53](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) / [ISO 27701](https://www.iso.org/standard/27701)

**Review owner** · Information owner

**Evidence** · Access review and label

**Escalation** · Revoke broad sharing and verify the recipient with the matter owner.
