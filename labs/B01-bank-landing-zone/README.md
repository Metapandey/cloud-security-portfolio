# B01 · Banking landing zone

Compile a banking landing zone inventory into a routing plan. Verify subscription, address, ownership and logging boundaries before emitting configuration.

[![Zone inventory and Network ranges feed Compare isolation. Output and review paths show Zone register and Overlapping networks.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py B01` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Check actual network policy and tenancy boundaries independently.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py B01 --out report-B01
python portfolio.py B01 --exception --out review-B01
python portfolio.py B01 --input labs/B01-bank-landing-zone/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `network-plan.json`. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Use three independent owners. The plan allocates four equal subnets per environment. Review with project 04 before any infrastructure plan.

| Field | Type | Example or record fields |
|---|---|---|
| `zones` | Array | id, subscription, network, owner, private, logs |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
{
  "zones": 3
}
```

Change `zones` as shown in the exception file. Expect `review` with these findings.

```json
[
  [
    "development",
    "production",
    "overlap"
  ]
]
```

Run `python -m unittest discover -s tests_local -k test_B01` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[CIS Benchmarks](https://www.cisecurity.org/benchmark/azure) / [Microsoft Cloud Security Benchmark](https://learn.microsoft.com/en-us/security/benchmark/azure/overview) / [Azure CAF](https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/) / [NIST SP 800-207](https://csrc.nist.gov/pubs/sp/800/207/final)

**Review owner** · Platform architect

**Evidence** · Policy results and reviewer record

**Escalation** · Split subscriptions and rerun the policy check before approving the release.
