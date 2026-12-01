# Google Cloud security review record

Copy this file for each review. Placeholders only: replace them with your own values.

| Field | Value |
|---|---|
| Project ID | contoso-security-lab |
| Date of review | 2026-00-00 |
| Reviewer | name |
| Baseline version | commit or date of `config/baseline.json` |
| Tools run | gcp_iam_audit.py, gcp_firewall_audit.py, scc_triage.py |

## Findings

| ID | Check | Target | Severity | Owner | Fix by | Status |
|---|---|---|---|---|---|---|
| 1 | IAM-02 | allUsers on a bucket | CRITICAL | name | date | open |

## Exceptions

| Finding | Reason | Compensating control | Owner | Expires |
|---|---|---|---|---|
| example | Partner needs TLS 1.0 until its upgrade | Traffic limited to a partner range | name | 2026-00-00 |

## Sign-off

- [ ] Every finding has an owner and a date
- [ ] Every exception has an expiry date
- [ ] The exports used are stored with this record
- [ ] Next review date set
