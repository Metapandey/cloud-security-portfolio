# Persona and exception register

## Personas

| Persona | Group | Owner | Membership source | Sign-in requirement | Device requirement | Policies |
|---|---|---|---|---|---|---|
| Employees | ZT-Employees | name | HR feed | MFA | Compliant device for native apps, limited session in a browser | CA003, CA005, CA006 |
| Contractors and BYOD | ZT-Contractors-Unmanaged | name | Access package | MFA | Limited session in a browser, no native apps | CA003, CA005, CA006 |
| Guests | none, type based | name | Access package | MFA | None | CA004 |
| Administrators | ZT-Admin-Accounts | name | Manual with approval | Phishing-resistant MFA | Compliant device | CA002 |
| Break-glass | ZT-BreakGlass | name | Manual | Credential in two places | None | Excluded everywhere |

## Exceptions

| Who or what | Policy | Reason | Owner | Expires | Reviewed |
|---|---|---|---|---|---|
| example: scanner service account | CA003 | Legacy client until replacement | name | 2027-01-31 | date |

An exception without an expiry is a permanent change to the design. Take it to the identity owner.
