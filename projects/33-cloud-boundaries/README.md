# 33 · Cloud security architecture

Review a proposed trust graph for missing inspection boundaries. Return a concrete shortest policy-violating path for each reachable protected service.

[![Design edges and Required controls feed Trace protected paths. Output and review paths show Reachability result and Missing inspection.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 33` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · The authored graph cannot establish the state of a live network.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 33 --out report-33
python portfolio.py 33 --exception --out review-33
python portfolio.py 33 --input projects/33-cloud-boundaries/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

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

The normal run should return `ready` and the following result.

```json
{
  "bypass_paths": {},
  "unreachable": []
}
```

Change `edges` as shown in the exception file. Expect `review` with these findings.

```json
[
  "db"
]
```

Run `python -m unittest discover -s tests_local -k test_33` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
