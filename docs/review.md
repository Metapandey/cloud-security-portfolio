# Security and reliability review

27 December 2026 | 83 projects | GitHub review branch

## What was tested

The [architecture directory](atlas.md) lists the decision and remaining verification for each project. The offline suite runs one focused example on each of 31 reference builds and two inputs on each of 52 local applications. A control failure in an intentionally weak synthetic tenant is an expected exercise outcome. It is distinct from a software defect. Example 02 models scheduling, 03 computes a local SQL aggregate, 04 checks parameters and 06 checks network ranges. The other 27 reference exercises run existing scripts with fixed sample arguments and verify an expected result and exit status.

This review covers local behavior, dependency advisories, credential hygiene, static validation and configuration policy. No attack simulation against live infrastructure, password testing, public endpoint probing, real records, cloud login, deployment, paid resources or certification assessment was performed. Fixture checks cannot establish production readiness. The website and LinkedIn are outside this change.

## Changes and residual scope

| Area | Finding or gap | Change and verification |
|---|---|---|
| Application packages | YAML installation was unpinned. The optional PDF reader had a version pin without artifact hashes. | PyYAML 6.0.5 and pypdf 7.4.2 now use verified wheels. pip-audit reported zero known advisories for those two pins. The PDF adapter remains restricted to small trusted text documents. |
| CI packages | A separate Python 3.12 resolution of Checkov 3.4.18 included 97 distributions. pip-audit returned 12 records representing seven distinct advisory IDs across three packages. The resolution can differ on Linux. | Removed the Python installation from CI. Use a digest-pinned Trivy image with no network, read-only source and built-in configuration checks. This does not certify every component in that image. |
| Workflow integrity | Moving Action tags, unpinned tool installations and automatic checkout credentials reduced repeatability. | Pinned Actions to commit IDs, disabled persisted checkout credentials, pinned tool versions and added weekly dependency update requests. Verify the [GitHub guidance](https://docs.github.com/en/actions/reference/security/secure-use) and [Trivy configuration options](https://trivy.dev/docs/latest/references/configuration/cli/trivy_config/). |
| Cloud access | Deployment and drift templates could run separately from the exercises. Saved plans and state can carry sensitive material. | Both workflows require a private repository, main branch and explicit opt-in. Keep state private. No local exercise produces a cloud plan or needs an account. |
| 06 and 07 | The disaster recovery app role could fall back to the master database login. Several infrastructure outputs included connection setup material. | Removed the fallback and the sensitive outputs. Scoped IAM database access to dr_app, required database TLS and closed the default security groups for new VPCs. Plan an isolated migration before adopting an existing VPC. |
| 03, 05, 09 | Storage controls were inconsistent across stacks. | Added explicit deny defaults and infrastructure encryption to the Terraform examples. Public and shared-key access are disabled for profile storage. Validate SKU support, private DNS and replication service access separately. Changing encryption may replace existing resources. |
| 07 and 16 | Broad network allowances exceeded the traffic needed for the illustrated examples. | Limited hybrid ingress to HTTPS on tagged targets and internal application egress to the named service ports. Check dependent services before adapting the examples. |
| 10 and 12 | Generated customer parameters needed stronger format checks. The example build pipeline downloaded an archive without verifying its digest. | Validate identifiers, IPv4 ranges and metadata. Assert generated values match committed fixtures. Verify the downloaded scanner before extraction. The external Azure DevOps template was not executed. |
| Local processing | Numeric inputs could include non-finite constants. Artifact names needed protection from collisions. | Reject non-finite constants and reserved report names. Exercise all 52 paired cases with an empty environment and socket creation disabled. |
| Local viewer | Optional loopback viewer and exported dashboard needed consistent browser and timeout controls. | Added connection timeout, same-origin resource policy, referrer suppression and an offline dashboard content policy. SQLite is created in memory for each run. |

### CI dependency evidence

| Resolved dependency | Unique identifiers reported by pip-audit |
|---|---|
| asteval 1.0.6 | PYSEC-2026-3807, GHSA-9w56-46f6-3qhx |
| ecdsa 0.19.2 | PYSEC-2026-1325 |
| orjson 3.13.0 | PYSEC-2026-4403, PYSEC-2026-4404, PYSEC-2026-4405, PYSEC-2026-4406 |

Advisory identifiers may include aliases. The removed tool was a CI dependency, separate from the two exercise dependencies. No claim is made about exploitability. Dependency versions reflect the review date. The GitHub integration exposed pull requests and workflow results but did not provide the repository's private security alert inventory.

## Credential hygiene

Gitleaks 8.30.1 initially flagged two public Microsoft identifiers. Verified the [Conditional Access Administrator role](https://learn.microsoft.com/en-us/entra/identity/role-based-access-control/permissions-reference) and the [Remove all access package assignments task](https://learn.microsoft.com/en-us/entra/id-governance/lifecycle-workflow-tasks). Each exception in `.gitleaks.toml` matches one exact identifier in one exact file. Both the checkout and repository history scans reported no remaining matches after verification. A pattern scan cannot prove that all historical secrets are absent.

## Infrastructure review

The initial [Trivy run](https://github.com/Metapandey/cloud-security-portfolio/actions/runs/52126924576) reported 23 advisories. The [first round of changes](https://github.com/Metapandey/cloud-security-portfolio/actions/runs/52128308206) reduced that count to 15. The [recovery and firewall retest](https://github.com/Metapandey/cloud-security-portfolio/actions/runs/52140068151) reported 14 across seven of 16 stacks. Two existing findings were fixed and one new key-management recommendation appeared. No findings were suppressed. These counts describe configuration recommendations on undeployed templates.

Project 06 now uses an internal load balancer on private subnets, an empty client list by default, private DNS with an approved zone ID and no internet gateway. Four mock-provider plans verified the defaults, a permitted HTTPS connection rule and rejection of public addresses and an unapproved zone. The tests also caught and corrected four invalid security group names. A real migration requires existing private connectivity and DNS. These changes can replace infrastructure. Review the [migration notes](../projects/06-cross-cloud-dr-aws/README.md) before considering any deployment.

| Project | Previous | Current | Decision |
|---|---:|---:|---|
| 02 AKS | 1 | 1 | AZU-0067 requests a customer-managed disk encryption set. The example supplies no key. |
| 03 Lakehouse | 4 | 4 | AZU-0010 requests a service bypass. Keep the private boundary. AZU-0057 and AZU-0058 recommend queue logging and geo-replication. AZU-0060 requests a customer-managed key. |
| 05 Recovery cache | 2 | 2 | AZU-0057 and AZU-0058 concern logging and geo-replication. Verify feature compatibility with the replication cache before budgeting them. |
| 06 AWS recovery | 3 | 2 | Resolved AWS-0053 and AWS-0133. AWS-0178 requests VPC flow logs. New AWS-0078 requests a customer-managed monitoring key. No custom key, paid retention or log destination was added. |
| 07 AWS transit | 1 | 1 | AWS-0017 requests a customer-managed key for log encryption. |
| 09 Virtual desktops | 3 | 3 | AZU-0010 conflicts with the deliberate no-bypass setting. AZU-0057 and AZU-0058 are generic recommendations for queue logging and geo-replication on a premium Azure Files account. Do not change storage tiers to clear them. |
| 16 Google security | 1 | 1 | The GCP-0074 location is line 76 of the [network template](../projects/16-google-cloud-security/terraform/network.tf), the explicit deny-all ingress block. Verified the direction and action. Keep the logged deny rule. The health-check allow rule is HTTPS only. |

The other nine stacks reported zero policy findings. The 14 advisories fall into three groups.

- Four request customer-managed keys. The reference templates retain provider-managed encryption where available.
- Seven concern monitoring or replication. [VPC flow logs](https://docs.aws.amazon.com/vpc/latest/userguide/flow-logs.html), [Azure logging](https://learn.microsoft.com/en-us/azure/storage/common/storage-analytics) and [storage redundancy](https://learn.microsoft.com/en-us/azure/storage/common/storage-redundancy) have cost or service compatibility implications. The recovery database uses the [included seven days of Standard monitoring](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/Database-Insights.html). The exercises make no monitoring API calls.
- Two recommend [trusted service bypasses](https://learn.microsoft.com/en-us/azure/storage/common/storage-network-security-trusted-azure-services) on private storage. One flags the deny-all firewall rule. Keep all three restrictions.

See the [policy definitions](https://github.com/aquasecurity/trivy-checks/tree/3fc6576ab5f6d86ecd3dd417e1c373b32bc5f292/checks/cloud) and review the SARIF files for each deployment separately.

## Repeat the checks

Use an isolated Python environment. The two install commands need access to verified wheels. The subsequent exercises need no network.

```sh
python -m pip install --require-hashes --only-binary=:all: -r requirements.txt -r projects/59-pdf-questions/requirements.txt
python -m unittest discover -s tests_local
python -m unittest discover -s labs
python walkthrough.py all
python gallery.py
terraform fmt -check -recursive
```

For an advisory refresh, use pip-audit in a separate environment. For local credential hygiene, run Gitleaks in redacted mode against the checkout. Review infrastructure policy reports separately from CI status. Syntax validation and a successful sample run do not imply that all policies passed.
