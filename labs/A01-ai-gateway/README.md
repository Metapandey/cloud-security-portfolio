# A01 · Zero Trust AI gateway

Authorize AI requests against caller entitlements and a cumulative token quota. Produce a routing manifest only for accepted requests, without accepting prompt bodies.

[![Client allowlist and Model requests feed Apply quota rules. Output and review paths show Approved routes and Denied request.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py A01` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · No real identity token or model endpoint is used by the fixture.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py A01 --out report-A01
python portfolio.py A01 --exception --out review-A01
python portfolio.py A01 --input labs/A01-ai-gateway/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `approved.json`. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

Each batch represents one accounting window in arrival order. Verification and route status come from trusted upstream records. This offline policy engine neither verifies credentials nor forwards traffic.

| Field | Type | Example or record fields |
|---|---|---|
| `clients` | Array | id, models, audience, quota |
| `requests` | Array | id, principal, model, audience, verified, private, tokens |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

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

Change `requests` as shown in the exception file. Expect `review` with these findings.

```json
[
  "r2"
]
```

Run `python -m unittest discover -s tests_local -k test_A01` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

## Reference points

[NIST SP 800-207](https://csrc.nist.gov/pubs/sp/800/207/final) / [OWASP API Top 10](https://owasp.org/www-project-api-security/) / [OWASP Top 10](https://owasp.org/www-project-top-ten/)

**Review owner** · AI platform lead

**Evidence** · Redacted policy decision

**Escalation** · Deny the request and verify identity, network policy and the deployment list.
