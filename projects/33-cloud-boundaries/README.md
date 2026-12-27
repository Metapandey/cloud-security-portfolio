# 33 · Cloud security architecture

Review a proposed trust graph for missing inspection boundaries. Return a concrete shortest policy-violating path for each reachable protected service.

[![Design edges and Required controls feed Trace protected paths. Output and review paths show Reachability result and Missing inspection.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 33` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · The authored graph cannot establish the state of a live network.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 33 --out report-33
python portfolio.py 33 --exception --out review-33
python portfolio.py 33 --input projects/33-cloud-boundaries/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use an authored diagram only. Edges are directed. An absent route is reported separately from an uninspected route. Correct the design and replay before changing policy.

| Field | Type | Example or record fields |
|---|---|---|
| `edges` | Array | src, dst |
| `entry` | Array | Values |
| `controls` | Array | Values |
| `protected` | Array | Values |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "bypass_paths": {},
  "unreachable": []
}
```

**Exception result** · `review` after changing `edges` in the sample.

```json
[
  "db"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_33`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
