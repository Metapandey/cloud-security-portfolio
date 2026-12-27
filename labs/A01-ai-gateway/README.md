# A01 · Zero Trust AI gateway

Authorize AI requests against caller entitlements and a cumulative token quota. Produce a routing manifest only for accepted requests, without accepting prompt bodies.

[![Client allowlist and Model requests feed Apply quota rules. Output and review paths show Approved routes and Denied request.](architecture.svg)](architecture.svg)

Run `python walkthrough.py A01` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · No real identity token or model endpoint is used by the fixture.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py A01 --out report-A01
python portfolio.py A01 --exception --out review-A01
python portfolio.py A01 --input labs/A01-ai-gateway/sample.json
```

Each new output directory contains `report.html` and `result.json`. Additional files for one or both runs include `approved.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Each batch represents one accounting window in arrival order. Verification and route status come from trusted upstream records. This offline policy engine neither verifies credentials nor forwards traffic.

| Field | Type | Example or record fields |
|---|---|---|
| `clients` | Array | id, models, audience, quota |
| `requests` | Array | id, principal, model, audience, verified, private, tokens |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "routes": [
    {
      "request": "r",
      "deployment": "small",
      "reserved": 60
    }
  ],
  "remaining": {
    "team": 40
  },
  "denied": {}
}
```

**Exception result** · `review` after changing `requests` in the sample.

```json
[
  "r2"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_A01`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

## Reference points

[NIST SP 800-207](https://csrc.nist.gov/pubs/sp/800/207/final) / [OWASP API Top 10](https://owasp.org/www-project-api-security/) / [OWASP Top 10](https://owasp.org/www-project-top-ten/)

**Review owner** · AI platform lead

**Evidence** · Redacted policy decision

**Escalation** · Deny the request and verify identity, network policy and the deployment list.
