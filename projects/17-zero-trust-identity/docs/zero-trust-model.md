# The identity model on one page

Zero Trust identity means every request is checked on identity, device and risk, with least privilege and an assumption that something is already compromised. Here that becomes four layers that are designed together.

| Layer | Question it answers | Where it lives in this project |
|---|---|---|
| Authentication | Is this really the person or workload? | CA001, CA002, CA003, CA004, CA007, authentication strengths |
| Device and session | Is the device managed and what may the session do? | CA005, CA006 |
| Risk | Is something off about this sign-in or this account? | CA008, CA009 |
| Privilege and workload | What can this identity do once in? | Eligible roles, separate admin accounts, managed identities, federated credentials |

## Persona matrix

| Persona | Proof of identity | Device | Reach | On rising risk |
|---|---|---|---|---|
| Employee | MFA | Compliant device for native apps, limited browser session otherwise | All apps | MFA, then password change at high user risk |
| Contractor or BYOD | MFA | Limited browser session only | Named apps through an access package | Same as employee |
| Guest | MFA | None required | Named apps through an access package | MFA |
| Administrator | Phishing-resistant MFA | Compliant device | Admin portals, through an eligible role | Block and investigate |
| Workload | Managed identity or federated credential | Not applicable | The resources it was granted | Alert on unusual sign-in location |
| Break-glass | Credential held in two places | None | Everything, for emergencies | Alert on any sign-in |

## Control to check map

| Control | Checker | Check ID |
|---|---|---|
| Legacy authentication blocked | `ca_coverage.py` | ZT-02 |
| Admin roles need phishing-resistant MFA | `ca_coverage.py` | ZT-03 |
| Employees and guests need MFA | `ca_coverage.py` | ZT-04, ZT-05 |
| Unmanaged devices limited | `ca_coverage.py`, `ca_whatif.py` | ZT-06 |
| Risk handled | `ca_coverage.py` | ZT-07 |
| Break-glass excluded | `ca_coverage.py` | ZT-01 |
| Report-only reviewed, not abandoned | `report_only_review.py`, `ca_coverage.py` | ZT-08 |
| Registration protected | `ca_coverage.py` | ZT-10 |
| Privileged access | `privilege_check.py` | ZT-12 to ZT-17 |
| Workload identity | `workload_check.py` | WI-01 to WI-06 |
