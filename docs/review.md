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

Gitleaks 8.30.1 initially flagged two public Microsoft identifiers. Verified the [Conditional Access Administrator role](https://learn.microsoft.com/en-us/entra/identity/role-based-access-control/permissions-reference) and the [Remove all access package assignments task](https://learn.microsoft.com/en-us/entra/id-governance/lifecycle-workflow-tasks). Each exception in `.gitleaks.toml` matches one exact identifier in one exact file. The checkout and a 50-commit history scan then reported no remaining matches. A pattern scan cannot prove that all historical secrets are absent.

## Infrastructure review

The [first isolated Trivy pass](https://github.com/Metapandey/cloud-security-portfolio/actions/runs/52126924576) reported 23 checks across 16 Terraform stacks. After hardening, the same checks reported 15 advisory results in seven stacks. Review the SARIF artifacts for the precise rule scope. These are configuration recommendations on undeployed templates. No rules were silenced or changed to reduce the count.

| Project | Before | After | Remaining decision |
|---|---:|---:|---|
| 02 AKS | 1 | 1 | AZU-0067 asks for a customer-managed disk encryption set. No key is supplied by this exercise. |
| 03 Lakehouse | 6 | 4 | AZU-0010 recommends a service bypass. Keep deny-by-default. AZU-0057, AZU-0058 and AZU-0060 require review of queue logging, regional redundancy and customer-managed encryption before deployment. |
| 05 Recovery cache | 4 | 2 | AZU-0057 and AZU-0058 concern queue logging and geo-replication. Confirm compatibility for temporary replication cache storage first. |
| 06 AWS recovery | 4 | 3 | AWS-0053 identifies the public failover load balancer. Client ingress defaults to empty. AWS-0133 and AWS-0178 cover database insights and VPC flow logs. Budget and scope telemetry before deployment. |
| 07 AWS transit | 1 | 1 | AWS-0017 asks for customer-managed log encryption. The sample provisions no key. |
| 07 Google interconnect | 2 | 0 | Restricted tagged targets to HTTPS. |
| 09 Virtual desktops | 4 | 3 | AZU-0010 conflicts with the deliberate no-bypass setting. AZU-0057 and AZU-0058 concern queue logging and redundancy on premium file storage. Verify service support separately. |
| 16 Google security | 1 | 1 | GCP-0074 reports a wide range. The explicit TCP allowances list individual ports. Verify the SARIF source against the deny-all rule before any rollout. |

The other eight stacks returned zero policy findings. Do not enable billable telemetry, weaken storage isolation, introduce a key service or switch storage tiers simply to clear an advisory. The [policy definitions](https://github.com/aquasecurity/trivy-checks/tree/3fc6576ab5f6d86ecd3dd417e1c373b32bc5f292/checks/cloud) explain these recommendations. A private deployment needs a separate architecture and cost review.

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
