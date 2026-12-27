# I02 · Ransomware recovery

Choose the newest verified, protected recovery point before a cutoff and reconstruct its text files into an isolated ZIP archive. Check the archive before release.

[![Restore points and Loss tolerance feed Choose eligible copy. Output and review paths show Loss estimate and RPO exceeded.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py I02` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Test recovered data integrity before allowing service traffic.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py I02 --out report-I02
python portfolio.py I02 --exception --out review-I02
python portfolio.py I02 --input labs/I02-recovery-vault/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `recovery.zip`. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Accept only trusted synthetic text snapshots. Immutable status and prior validation are input attestations. No content is executed or restored in place. Check the isolated copy before authorizing any service restart.

| Field | Type | Example or record fields |
|---|---|---|
| `points` | Array | id, minute, locked, verified, files |
| `cutoff` | Integer | `100` |
| `max_loss` | Integer | `40` |
| `authorized` | Boolean | `True` |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "selected": "snap1",
  "count": 1,
  "loss_minutes": 30
}
```

Change `max_loss` as shown in the exception file. Expect `review` with these findings.

```json
[
  "RPO exceeded"
]
```

Run `python -m unittest discover -s tests_local -k test_I02` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[NIST CSF 2.0](https://www.nist.gov/cyberframework) / [CIS Controls](https://www.cisecurity.org/controls)

**Review owner** · Recovery lead

**Evidence** · Restore verification report

**Escalation** · Keep recovery isolated and repeat integrity checks using a known good copy.
