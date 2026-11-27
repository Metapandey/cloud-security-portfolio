# Tagging standard

Five tags are required on every resource. They answer who pays, who runs it, what it is for and how much care it needs. The same list lives in `config/tagging-standard.json`, which `scripts/tag_compliance.py` and the policy in `bicep/tag-policy.bicep` and `terraform/` use.

| Tag | Example | Rule | Why |
|---|---|---|---|
| `customer` | `contoso-bank` | Lower case, one per customer or business unit | Showback and chargeback |
| `environment` | `prod` | One of `prod`, `test`, `dev`, `shared` | Decides schedules, reservations and who must approve changes |
| `owner` | `platform-bank@contoso.example` | A team mailbox, not a person | Someone to ask before a resize or delete |
| `cost_centre` | `CC-1100` | `CC-` and four digits | Joins cost to the customer's finance system |
| `application` | `core-banking` | Short name of the service | Shows the cost of a service across resource groups |

## How tags get applied

1. **Resource group first.** Tag the group. Deployment templates pass the same tags to every resource.
2. **Backfill with a script.** `scripts/Set-TagsFromResourceGroup.ps1 -WhatIf` copies missing tags from the group. It never overwrites a value.
3. **Policy audits, then denies.** The tag policy starts in `Audit`. When `tag_compliance.py` reports at least 95%, switch it to `Deny` so new resources must carry the tags.
4. **Report what is left.** The monthly review shows the share of cost with no cost centre. That number is the backlog.

## Limits to know

- Not every Azure resource type supports tags, and some billing lines (marketplace, some support charges) arrive with no tags. Allocate those by rule, for example in proportion to tagged spend, and write the rule down.
- Tags on a resource group do not flow to its resources by themselves. Use the backfill script, a Modify policy with a managed identity, or the deployment template.
- Costs show tags from the time they were applied. Tagging later does not rewrite history.
