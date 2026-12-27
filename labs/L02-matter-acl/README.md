# L02 · Confidential matter workspace

Reconcile actual document readers against matter membership. Generate a removal-only correction plan without granting access to anyone.

[![Matter members and Document access feed Compare recipients. Output and review paths show Action summary and Excess access.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py L02` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Confirm ethical walls and inherited access with the matter owner.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py L02 --out report-L02
python portfolio.py L02 --exception --out review-L02
python portfolio.py L02 --input labs/L02-matter-acl/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `removals.json`. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

A missing matter has no permitted readers. Confirm inherited permissions, guest identities and document labels before accepting the proposed removals.

| Field | Type | Example or record fields |
|---|---|---|
| `matters` | Array | id, members |
| `documents` | Array | id, matter, label, readers, anonymous |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "documents": 1,
  "action_count": 0
}
```

Change `documents` as shown in the exception file. Expect `review` with these findings.

```json
[
  "memo"
]
```

Run `python -m unittest discover -s tests_local -k test_L02` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[NIST SP 800-53](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) / [ISO 27701](https://www.iso.org/standard/27701)

**Review owner** · Information owner

**Evidence** · Access review and label

**Escalation** · Revoke broad sharing and verify the recipient with the matter owner.
