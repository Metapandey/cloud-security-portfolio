# I02 · Ransomware recovery

Choose the newest verified, protected recovery point before a cutoff and reconstruct its text files into an isolated ZIP archive. Check the archive before release.

[![Restore points and Loss tolerance feed Choose eligible copy. Output and review paths show Loss estimate and RPO exceeded.](architecture.svg)](architecture.svg)

Run `python walkthrough.py I02` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Test recovered data integrity before allowing service traffic.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py I02 --out report-I02
python portfolio.py I02 --exception --out review-I02
python portfolio.py I02 --input labs/I02-recovery-vault/sample.json
```

Each new output directory contains `report.html` and `result.json`. Additional files for one or both runs include `recovery.zip`. Use a fresh path for each run and keep real data outside the checkout.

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

**Sample result** · `ready`

```json
{
  "selected": "snap1",
  "count": 1,
  "loss_minutes": 30
}
```

**Exception result** · `review` after changing `max_loss` in the sample.

```json
[
  "RPO exceeded"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_I02`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[NIST CSF 2.0](https://www.nist.gov/cyberframework) / [CIS Controls](https://www.cisecurity.org/controls)

**Review owner** · Recovery lead

**Evidence** · Restore verification report

**Escalation** · Keep recovery isolated and repeat integrity checks using a known good copy.
