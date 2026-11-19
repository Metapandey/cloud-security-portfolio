# Control themes and where the landing zone covers them

This is a working map from common control themes to the pieces in this folder. It is a starting point for an evidence conversation, not a certification claim. Control references name the family only. Confirm the exact control wording against the current version of each standard before you use it in an audit.

| Theme | ISO 27001 area | HIPAA Security Rule area | GDPR | SOC 2 criteria family | Covered by |
|---|---|---|---|---|---|
| Resource location and data residency | Asset and supplier controls | Not a direct safeguard | Article 44 onward, transfers | Common criteria, logical access | `allowed-locations` in the baseline initiative |
| Encryption in transit | Cryptography | Transmission security | Article 32 | Common criteria, logical access | `storage-secure-transfer` |
| Network exposure | Network security | Technical safeguards, access control | Article 32 | Common criteria, logical access | `storage-restrict-network`, `nic-no-public-ip`, `subnet-requires-nsg`, NSG deny rule, private endpoint |
| Secrets and key handling | Cryptography, access control | Technical safeguards, access control | Article 32 | Common criteria, logical access | Key Vault with RBAC, purge protection, private access only |
| Logging and monitoring | Operations security, logging | Audit controls | Article 32 | Common criteria, system operations | Log Analytics workspace, activity log export, Key Vault audit logs |
| Threat detection | Operations security | Security incident procedures | Article 33 support | Common criteria, system operations | Defender for Cloud plans |
| Ownership and accountability | Organisation of information security | Administrative safeguards | Article 5 accountability | Common criteria, control environment | Required tag, management group structure |
| Change control | Operations security | Evaluation | Article 25 | Common criteria, change management | Everything as Bicep in source control, report-only first rollout |

## How to extend it

1. Assign the built-in regulatory initiative for each framework you are held to, using `regulatoryInitiativeIds` in `policy.parameters.json`. They run in report-only mode and populate the Regulatory compliance view in Defender for Cloud.
2. Keep gaps in a risk register next to this table. A control with no policy behind it still needs an owner and an evidence source.
3. Review the table when a standard is revised or when you add a new service to the platform.
