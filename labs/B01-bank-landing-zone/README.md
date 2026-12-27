# B01 · Banking landing zone

Compile a banking landing zone inventory into a routing plan. Verify subscription, address, ownership and logging boundaries before emitting configuration.

[![Zone inventory and Network ranges feed Compare isolation. Output and review paths show Zone register and Overlapping networks.](architecture.svg)](architecture.svg)

Run `python walkthrough.py B01` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Check actual network policy and tenancy boundaries independently.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py B01 --out report-B01
python portfolio.py B01 --exception --out review-B01
python portfolio.py B01 --input labs/B01-bank-landing-zone/sample.json
```

Each new output directory contains `report.html` and `result.json`. Additional files for one or both runs include `network-plan.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Use three independent owners. The plan allocates four equal subnets per environment. Review with project 04 before any infrastructure plan.

| Field | Type | Example or record fields |
|---|---|---|
| `zones` | Array | id, subscription, network, owner, private, logs |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "zones": 3
}
```

**Exception result** · `review` after changing `zones` in the sample.

```json
[
  [
    "development",
    "production",
    "overlap"
  ]
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_B01`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[CIS Benchmarks](https://www.cisecurity.org/benchmark/azure) / [Microsoft Cloud Security Benchmark](https://learn.microsoft.com/en-us/security/benchmark/azure/overview) / [Azure CAF](https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/) / [NIST SP 800-207](https://csrc.nist.gov/pubs/sp/800/207/final)

**Review owner** · Platform architect

**Evidence** · Policy results and reviewer record

**Escalation** · Split subscriptions and rerun the policy check before approving the release.
