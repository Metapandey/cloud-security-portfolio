# 40 · ExpressRoute and multi-vendor firewalls

Calculate primary and alternate egress choices from an authored route table. Require a second healthy firewall vendor for each destination.

[![Approved paths and Destinations feed Choose alternate. Output and review paths show Continuity matrix and No independent path.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 40` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Vendor diversity alone cannot prove physical circuit diversity.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 40 --out report-40
python portfolio.py 40 --exception --out review-40
python portfolio.py 40 --input projects/40-route-continuity/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

This is an offline design calculation. Longest prefix wins, then the supplied preference. Validate provider-specific BGP behavior and return paths separately.

| Field | Type | Example or record fields |
|---|---|---|
| `paths` | Array | id, vendor, prefix, preference, healthy |
| `destinations` | Array | Values |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "10.0.1.8": {
    "primary": "east",
    "alternate": "west"
  },
  "10.0.2.9": {
    "primary": "east",
    "alternate": "west"
  }
}
```

Change `paths` as shown in the exception file. Expect `review` with these findings.

```json
[
  "10.0.1.8",
  "10.0.2.9"
]
```

Run `python -m unittest discover -s tests_local -k test_40` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.
