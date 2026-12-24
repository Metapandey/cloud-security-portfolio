# Module standards

Rules that keep shared modules safe to reuse across many customers.

## What goes in a module

- One job per module (a spoke network, a storage account, a vault). If the description needs "and", split it.
- Security settings are fixed inside the module. A caller can choose the name, size and network, never whether TLS 1.2, soft delete or purge protection is on.
- Every input has a type and a description. Inputs that can break naming or routing have a `validation` block.
- Outputs return IDs and names, never secrets.

## Naming

`<type>-<customer>-<env>-<purpose>` for most resources, for example `vnet-contoso-prod`, `rg-contoso-prod-workload`. Storage accounts drop the dashes and stay under 24 characters. Key Vault names add a short hash because they are global and soft deleted names stay reserved.

## Tags

Every resource gets `customer`, `environment`, `owner`, `cost_centre`, `application` and `managed_by`. Cost reporting (project 13) and drift checks (project 11) depend on them.

## Versions and change

- Pin provider versions with `~>` and Terraform with `required_version`.
- When modules move to their own repository, tag releases (`v1.4.0`) and reference the tag, not a branch.
- A breaking change to an input is a new major version. Customers move to it one at a time through the pipeline.

## Review

- Every change goes through a pull request with the plan attached by the pipeline.
- A change that affects all customers is planned for all of them before it merges. The matrix plan does this.
- Apply only the saved plan that was reviewed.

## Terraform, Bicep or ARM

| Use | When |
|---|---|
| Terraform | Multi-subscription and multi-customer stacks, anything that also touches AWS or Google Cloud, anything that needs state and drift detection |
| Bicep | Azure-only resources owned by one team, subscription or management group scope deployments, policy and landing zone work |
| ARM JSON | Services whose own tooling exports ARM, such as Data Factory publishing, or estates that already have ARM pipelines. New work goes to Bicep, and `az bicep decompile` converts when it is time |
