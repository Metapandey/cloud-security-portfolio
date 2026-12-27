# 40 · ExpressRoute and multi-vendor firewalls

Calculate primary and alternate egress choices from an authored route table. Require a second healthy firewall vendor for each destination.

[![Approved paths and Destinations feed Choose alternate. Output and review paths show Continuity matrix and No independent path.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 40` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Vendor diversity alone cannot prove physical circuit diversity.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 40 --out report-40
python portfolio.py 40 --exception --out review-40
python portfolio.py 40 --input projects/40-route-continuity/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

This is an offline design calculation. Longest prefix wins, then the supplied preference. Validate provider-specific BGP behavior and return paths separately.

| Field | Type | Example or record fields |
|---|---|---|
| `paths` | Array | id, vendor, prefix, preference, healthy |
| `destinations` | Array | Values |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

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

**Exception result** · `review` after changing `paths` in the sample.

```json
[
  "10.0.1.8",
  "10.0.2.9"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_40`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.
