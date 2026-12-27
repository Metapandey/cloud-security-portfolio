# 06. Cross-cloud disaster recovery and migrations (Azure to AWS)

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 06: Cross-cloud disaster recovery and migrations (Azure to AWS). Recover an Azure workload in AWS without depending on the same cloud" width="100%"></p>

A disaster recovery site in AWS for a workload that runs in Azure. The site is a pilot light: the network, load balancer, database and server image are always there, and the application servers start only when you fail over. It also shows how DNS moves users and how data stays in sync across the two clouds.

All names, IDs, IP addresses and data in this folder are placeholders or synthetic. Nothing here comes from a real customer. The Terraform passes `terraform fmt` and `terraform validate` in this repository's GitHub Actions workflow (see `docs/terraform-workflow.md` at the repository root), but it has not been planned or applied against a real AWS account. The scripts passed a shell syntax check and were not run. The runbook SQL was not run against a database. Test everything in a lab account first and expect small provider fixes.

## Overview

Running a disaster recovery site in a second cloud protects against the loss of a whole provider or region, and it avoids depending on the same control plane that just failed. The cost of copying a full production estate is high, so a common pattern is a pilot light: keep the data current and the plumbing ready, and keep compute switched off until it is needed. This project builds that pattern and the runbooks to use it.

### At a glance

| | |
|---|---|
| **Scenario** | A workload runs in Azure and the business wants recovery that does not depend on the same cloud. |
| **Use it when** | A regulator or customer asks for a second provider, or you want a warm standby while moving between clouds. |
| **Look elsewhere when** | A second Azure region meets the requirement (it is simpler, see project 08), or the RTO is minutes and needs active-active. |
| **You get** | Terraform for an AWS pilot light site with VPN, load balancer, database replica and DNS failover, plus failover and failback runbooks. |
| **Main tools** | AWS VPC, Auto Scaling, RDS PostgreSQL, Route 53, Site-to-Site VPN, Terraform |
| **Effort** | A day to build in a lab. A failover test takes an afternoon. |

## Where it is used

- Companies that run in Azure and want a second cloud as a recovery site, to lower risk or to satisfy a regulator
- Software companies that must show customers a tested recovery plan for their hosted product
- Teams moving between clouds that use the target as a warm standby while they migrate
- Workloads that cannot run active in two places but must come back within hours, not days

## My work on this

This folder is a generic rebuild. The real work, at an earlier employer for a software company, covered:

- Building an AWS failover site for an Azure environment with Terraform, so it could be built the same way each time
- Writing and running documented failover and failback procedures
- Planning the migration waves into Azure from on-premises, AWS, Google Cloud and private cloud (see project 05)

Not in this folder: the Azure side of the VPN, the application image build, the real database engine and its replication method, and the migration wave planning. The database here is PostgreSQL with logical replication, used as a worked example. Use the method that fits your own engine.

## What it builds

- Two private ingress subnets and two workload subnets across two availability zones. Neither tier has an internet gateway.
- A site to site VPN to the primary environment
- An internal load balancer with HTTPS, a launch template and an auto scaling group that stays at zero servers
- A PostgreSQL database that receives replicated data, with the master password in Secrets Manager
- Interface endpoints so servers can be reached with Session Manager and no SSH
- Route 53 health check and failover records between the primary and the load balancer
- A script to scale the application tier, and runbooks for failover, failback and testing

## Architecture

[![Primary site CIDR and Recovery VPC defaults feed Compare address space. Output and review paths show Four recovery subnets and Overlapping ranges.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 06` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Network arithmetic cannot confirm VPN readiness or recovery time.

### Reference design


```mermaid
flowchart LR
    U[Private clients] --> DNS[Private Route 53<br/>failover records]
    DNS -->|healthy| P[Primary site in Azure]
    DNS -.->|primary fails health check| ALB[Internal AWS load balancer]
    subgraph AWS[AWS DR site, pilot light]
      ALB --> ASG[App servers<br/>auto scaling group<br/>zero until failover]
      ASG --> DB[(PostgreSQL<br/>subscriber)]
    end
    P -->|logical replication over VPN| DB
    HC[Health check] -.-> P
```

## Failover sequence

```mermaid
sequenceDiagram
    participant IL as Incident lead
    participant Op as Operator
    participant DB as AWS database
    participant ASG as App servers
    participant R53 as Route 53
    IL->>IL: Confirm primary is down, record start time
    Op->>DB: Record replication state
    Op->>DB: Drop subscription, fix sequences
    Op->>ASG: Scale from 0 to 2
    ASG-->>Op: Targets healthy
    R53-->>R53: Primary check fails, answer with load balancer
    Op->>IL: Verification passed
    IL->>IL: Record end time
```

## Deploy

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values
terraform init
terraform validate
terraform plan -out tfplan
terraform apply tfplan
```

The recovery endpoint serves clients with private routing and DNS. The client-facing listener accepts HTTPS only. The existing Route 53 zone must be private and resolvable from the client network. Supply its domain as `private_zone_name` and confirm its identifier in `route53_zone_id`. The primary still has an externally reachable health-check address. Verify the client path independently of the primary site before rehearsing failover.

The allowed client list starts empty. Provide only approved private client ranges in `approved_https_sources`. Existing deployments need a migration plan. Rename `public_subnet_cidrs` to `ingress_subnet_cidrs`, plan load balancer replacement, and verify the private routes before retiring public DNS. Do not apply this example to a public service without redesigning access.

The database uses Standard Database Insights with the [included seven-day history](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PerfInsights.Overview.cost.html). No API polling, paid retention or additional monitoring agents are configured. Deploying the reference stack itself would still incur normal AWS charges.

Prerequisites: an AWS account and region, a private hosted zone in Route 53, an ACM certificate for the application name, an AMI for the application server and the public IP of the Azure VPN gateway.

### Verify without cloud access

From the Terraform directory, use Terraform 1.7 or later with the AWS provider installed. The four plans use a mock provider. No state backend, login or application credentials are needed.

```sh
terraform init -backend=false
terraform test
```

## After deploy

1. Configure the Azure end of the VPN with the tunnel addresses and the approved private handoff process. Keep generated credentials out of logs and protect remote state.
2. Reboot the database once so the logical replication setting applies.
3. On the primary database, create a publication. On the AWS database, create a subscription to it over the VPN. Wait for the initial copy to finish.
4. Test the load balancer by scaling up a single server for a short time, then scaling back to zero.

### Run it through the shared Terraform workflow

This project is Terraform first, so the steps above already use it. The shared workflow keeps its state in Azure Storage and logs in to AWS with OIDC.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values, never commit this file
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

Through GitHub Actions: run the `terraform-deploy` workflow with stack `P06_AWS_DR_SITE`. It plans with OIDC and remote state, checks the plan against the project 11 policy rules, and applies the saved plan only after a reviewer approves. The repository CI runs `terraform fmt` and `terraform validate` on this stack on every change. See `docs/terraform-workflow.md` at the repository root.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 06: Agree targets and scope, Fill in the variables, Build the lab site, Verify the plumbing, Promote through review, Drill and report" width="100%"></p>

#### Step 1. Agree targets and scope

Start with the application owner: agree the recovery time and data loss targets, and confirm a pilot light fits (hours to recover, not minutes). Get the DR region and AWS account approved and access controlled, and check there is no address overlap between the VPC, Azure and on-premises. Pick the replication method that fits the real database engine, since the PostgreSQL logical replication here is a worked example. Use the Checklist in `README.md` as the agenda.

**Done when:** targets, DR account and a non-overlapping address range are written down and signed off by the owner.

#### Step 2. Fill in the variables

Gather the prerequisites: a private Route 53 hosted zone, an ACM certificate for the application name, an AMI built from the same pipeline as the primary, and the public IP of the Azure VPN gateway. Copy `terraform/terraform.tfvars.example` and fill in real values, never committing the result.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values
```

**Done when:** `terraform validate` passes with the real variable file.

#### Step 3. Build the lab site

Deploy into a lab account first. Then configure the Azure end of the VPN with the approved private VPN handoff, reboot the database once so logical replication applies, and create the publication on the primary and the subscription on the AWS database.

```bash
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

**Done when:** the tunnels are up and the initial database copy has finished.

#### Step 4. Verify the plumbing

Run the Verify checks from `README.md`. The VPN status comes from the AWS CLI, replication state from `pg_stat_subscription` on the AWS database, and `scripts/dr-site.sh` confirms the app tier is at zero with healthy plumbing. Briefly scale one server up to test the load balancer, then back down.

```bash
aws ec2 describe-vpn-connections --query 'VpnConnections[0].VgwTelemetry[].Status'
./scripts/dr-site.sh status <asg-name> <target-group-arn>
dig +short app.example.com
```

**Done when:** VPN is up, `latest_end_time` is current, the group is at zero and DNS answers with the primary.

#### Step 5. Promote through review

For the production account, run the `terraform-deploy` GitHub Actions workflow with stack `P06_AWS_DR_SITE`. It plans with OIDC and remote state, checks the plan against the project 11 policy rules and applies the saved plan only after a reviewer approves. Add the alerts the Checklist asks for: tunnel down and replication lag above the agreed data loss window.

**Done when:** the approved plan is applied in production and both alerts fire in a test.

#### Step 6. Drill and report

Run a full drill with `runbooks/failover.md`, which covers the decision, recording replication state, promoting the database, fixing sequences, scaling the app tier and moving DNS. Return with `runbooks/failback.md` and record times, data loss and findings in `runbooks/dr-test-report.md`. Repeat at least twice a year.

```bash
./scripts/dr-site.sh up <asg-name> 2
./scripts/dr-site.sh down <asg-name>
```

**Done when:** a signed DR test report shows measured recovery time and data loss against the agreed targets.

<!-- rollout:end -->

## Verify

```bash
# VPN is up
aws ec2 describe-vpn-connections --query 'VpnConnections[0].VgwTelemetry[].Status'

# Replication is running (on the AWS database)
SELECT subname, latest_end_time FROM pg_stat_subscription;

# The app tier is at zero and the plumbing is healthy
./scripts/dr-site.sh status <asg-name> <target-group-arn>

# DNS currently answers with the primary
dig +short app.example.com
```

Then run a drill with `runbooks/failover.md` and fill in `runbooks/dr-test-report.md`. The drill is the real test of the design.

## Folder contents

| Path | What it is |
|---|---|
| `terraform/` | Network, VPN, endpoints, compute, database and DNS |
| `scripts/dr-site.sh` | Status, scale up and scale down for the application tier |
| `runbooks/failover.md` | Step by step failover with decision points |
| `runbooks/failback.md` | Reverse replication and return to the primary |
| `runbooks/dr-test-report.md` | Evidence template for each drill |

## Design decisions

| Decision | Reason |
|---|---|
| Pilot light, not active active | Much lower cost. The trade is a longer recovery time, which the drills measure. |
| Database always running | Data must already be there. Rebuilding data at failover is slow and risky. |
| Auto scaling group held at zero | Failover is one scaling action, and the group keeps launch settings and health checks ready. |
| Terraform ignores desired capacity | The failover script changes it and Terraform must not undo that. |
| DNS failover with a 60 second TTL | Clients move quickly, and Route 53 can switch on its own or be forced. |
| Health check is not the only trigger | A failed check can be a network blip. A person confirms before the database is promoted. |
| No internet route and no SSH | Servers are reached through Session Manager and talk only to the VPC and the primary over the VPN. |
| Application database identity | The instance role can connect only as `dr_app`. In a private deployment, provision that PostgreSQL role with `rds_iam` and minimum schema grants. The application must request temporary IAM authentication and verify the database TLS certificate. Keep the RDS-managed administrator separate. See [AWS IAM database access](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/UsingWithRDS.IAMDBAuth.IAMPolicy.html). |
| Standalone security group rule resources | Inline and standalone rules together make Terraform overwrite rules. |
| Sequence fix in the runbook | Logical replication copies rows but not sequence values, so new rows could reuse old ids. |

## Checklist

- [ ] Recovery time and data loss targets agreed with the application owner
- [ ] DR region and account approved and access controlled
- [ ] No address overlap between the VPC, Azure and on-premises
- [ ] VPN tunnels up, and an alert on tunnel down
- [ ] Replication lag monitored, with an alert above the agreed data loss window
- [ ] Application image built from the same pipeline as the primary
- [ ] Application settings for the DR database stored in a place the runbook names
- [ ] Failover and failback drills run and reported at least twice a year

## Going further

- Add a second VPN tunnel through another path, or use a dedicated link, for more reliable replication.
- Add a CloudWatch alarm on replication lag and on tunnel state.
- Add cross-region backups of the database for protection against corruption that replicates.
- Build the AMI in a pipeline and share it to the DR account on every release.
- Add a scheduled, automated drill that scales up, tests, and scales down, with the results written to a report.
- Mirror the pattern in Google Cloud and compare cost and recovery time.
