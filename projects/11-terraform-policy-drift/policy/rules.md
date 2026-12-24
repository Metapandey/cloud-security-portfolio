# Policy rules

Each rule has an ID so that findings, exceptions and reports can refer to it. The Python checker (`scripts/check_plan.py`) and the Rego policies (`policy/rego/`) implement the same rules. Use whichever your pipeline already runs.

| ID | Resource | Rule | Why |
|---|---|---|---|
| AZ-STG-001 | Storage account | HTTPS only must stay on | Stops data in clear text |
| AZ-STG-002 | Storage account | Minimum TLS 1.2 | Older TLS versions are broken and out of support |
| AZ-STG-003 | Storage account | Public blob access must be off | The most common cause of cloud data leaks |
| AZ-STG-004 | Storage account | Public network access off when tagged `environment = prod` | Production data reached only through private endpoints |
| AZ-NSG-001 | NSG and NSG rules | No inbound allow from any or Internet to SSH (22) or RDP (3389) | Management ports open to the internet are scanned within minutes |
| AZ-KV-001 | Key Vault | Purge protection on | Deleted secrets and keys stay recoverable, even from an admin |
| AZ-TAG-001 | Any `azurerm` resource that supports tags | `owner`, `environment` and `cost_centre` present | Ownership, drift triage and cost reporting depend on them. Same names as the tagging standard in project 13 |
| AZ-DEL-001 | Stateful resources | Destroy or replace of storage, Key Vault, SQL database or Recovery Services vault | Data loss. Needs an approved exception for that address |

## Exceptions

An exception lives in `policy/exceptions.json` and names one rule, one resource address, a reason, who approved it and an expiry date. An expired exception stops counting, so the finding comes back on its own. Exceptions change through a pull request reviewed by the security owners in `CODEOWNERS`.
