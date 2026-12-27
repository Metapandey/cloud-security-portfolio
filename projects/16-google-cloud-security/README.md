# 16. Google Cloud security

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 16: Google Cloud security. Least privilege, segmented networks and guardrails that start in dry run" width="100%"></p>

A security baseline for a Google Cloud project: least-privilege IAM, a segmented VPC with deny by default firewall rules written against service accounts, Cloud Armor in front of Cloud Run, a VPC Service Controls perimeter that starts in dry run, Security Command Center triage, and checkers that show where a real project differs from the baseline.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer. Terraform was not available in the environment that built this, so `terraform fmt` and `terraform validate` were not run here: the HCL was parsed with a Python HCL parser and read through, and this repository's GitHub Actions workflow runs both on the stack (see `docs/terraform-workflow.md` at the repository root). Nothing has been planned or applied against a real project. The three Python checkers were run on the sample data and their real output is in the Verify section, the JSON files were parsed and the two shell scripts passed `bash -n`. The `gcloud` commands, the Cloud Logging queries and the BigQuery SQL were not run against a project, so check field names against your own exports first. Test everything in a lab project first and expect small provider fixes.

## Overview

Most Google Cloud projects start with the defaults: a default network with open SSH and RDP rules, the default compute service account holding Editor, a few downloaded service account keys, and a bucket somebody made public to share a file. None of that is exotic, and all of it shows up in a breach review. This project puts a standard in place and gives you tools to measure drift from it.

The baseline is a small set of controls that fit together. Identity comes first: one service account per workload, no user-managed keys, Owner limited to a break-glass group. The network follows the identities: three tier subnets, a deny rule for ingress and egress, and tier-to-tier rules that name the source and target service account, so a rule follows the workload and cannot be joined by setting a network tag. Edge and data guardrails come next: Cloud Armor with WAF, rate limit and adaptive protection, and a VPC Service Controls perimeter around the data services. Both start in preview or dry run, because a guardrail that blocks the wrong thing teaches people to switch guardrails off. Logging, change alerts and Security Command Center triage close the loop so you can see when something moves.

### At a glance

| | |
|---|---|
| **Scenario** | A Google Cloud project runs workloads on defaults. You need to know where it is exposed, fix that in order, and hold the line afterwards. |
| **Use it when** | You take over or review a project, set a baseline for new ones, or need evidence for IAM, network and logging controls on Google Cloud. |
| **Look elsewhere when** | You need multi-cloud posture in one view (use project 36 for Defender for Cloud CSPM), or the question is hybrid connectivity (see project 07). |
| **You get** | A Terraform stack, three Python checkers that run on sample data, Cloud Logging queries, a notification script, six runbooks and two record templates. |
| **Main tools** | Terraform (Google provider), Cloud IAM, VPC firewall rules, Cloud Armor, VPC Service Controls, Security Command Center, GKE Autopilot, Cloud Run, Cloud Logging, gcloud, Python |
| **Effort** | A day to run the checks and deploy to a lab, two weeks of dry run before anything is enforced. |

## Where it is used

- Banking and finance teams that run data platforms or APIs on Google Cloud and must show least privilege and data exfiltration controls
- Healthcare and legal firms that keep sensitive records in Cloud Storage or BigQuery and need a perimeter plus audit logs
- Hospitality and education organisations that inherited projects with default networks and shared service account keys
- Managed service providers and platform teams that apply the same project baseline to many projects and need one report per project

## My work on this

This folder is a generic rebuild. The real work covered:

- Least-privilege IAM on Google Cloud
- VPC segmentation
- Security Command Center posture monitoring
- Cloud Armor and firewall policies
- VPC Service Controls
- Securing workloads on GKE and Cloud Run

Not in this folder: any customer project, organisation structure, folder layout or policy values, the Security Command Center tier and its custom modules, real IP ranges, domains and identities, and any figures from the engagements. The ranges, sensitive ports and fix times are examples.

## What it builds

- A baseline file with allowed domains, the break-glass group, sensitive ports and fix times per severity
- A Terraform stack: custom VPC with three tier subnets and flow logs, deny by default ingress and egress, tier rules written against service accounts, private Google API access through DNS, one service account per tier and for Cloud Run, a read-only audit role, admin and data access audit logs, a long-retention log bucket and sink, and alert policies for IAM, firewall, key and organisation policy changes
- Optional pieces that switch on only when their value is set: project organisation policies, an external HTTPS load balancer with a managed certificate, a private GKE Autopilot cluster and a VPC Service Controls perimeter
- Cloud Armor with WAF rule sets, a rate limit and Adaptive Protection, in preview mode by default
- A Cloud Run service with internal only ingress, its own identity and VPC egress
- `gcp_iam_audit.py`, `gcp_firewall_audit.py` and `scc_triage.py`, which run on exported data
- Read-only export and Security Command Center notification scripts
- Cloud Logging queries and a BigQuery query, six runbooks and two templates

## Architecture

The web tier accepts HTTPS health checks from the documented probe ranges. Use a TLS health endpoint on port 443. The broad port match in the logged ingress deny rule intentionally covers every protocol.

[![IAM policy export and Service accounts feed Compare baseline. Output and review paths show Severity report and Excess privilege.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 16` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Include inherited organization roles in a deployment review.

### Reference design


```mermaid
flowchart TB
    subgraph Org[Organisation]
      POL[Organisation policies]
      SCC[Security Command Center]
      PERIM[VPC Service Controls perimeter, dry run first]
    end
    subgraph Proj[Project]
      subgraph Edge[Public edge]
        LB[HTTPS load balancer]
        ARMOR[Cloud Armor: WAF, rate limit]
      end
      subgraph VPC[Custom VPC, deny by default]
        WEB[web subnet<br/>web service account]
        APP[app subnet<br/>app service account]
        DATA[data subnet<br/>data service account]
        RUN[Cloud Run, internal ingress]
        GKE[GKE Autopilot, private]
      end
      DNS[Private DNS for Google APIs]
      LOGS[(Audit log bucket, retained)]
      ALERT[Alert policies]
    end
    USER[Internet users] --> ARMOR --> LB --> RUN
    WEB -->|tcp 8080| APP -->|tcp 5432| DATA
    RUN --> DNS
    VPC -->|Google APIs only| PERIM
    Proj -->|audit sink| LOGS
    LOGS --> ALERT
    SCC -->|findings| TRIAGE[Triage script and owners]
    POL -. guardrails .-> Proj
```

## Guardrail rollout flow

The controls that can block traffic (Cloud Armor, the perimeter, organisation policies) all follow the same path.

```mermaid
flowchart LR
    A[Create in preview or dry run] --> B[Collect matches for two weeks]
    B --> C{Any expected traffic matched?}
    C -->|yes| D[Add exclusion, ingress rule or egress rule]
    D --> B
    C -->|no, only unexpected| E[Record the change in change-record.md]
    E --> F[Enforce one control]
    F --> G{Complaints or failures in the first hour?}
    G -->|yes| H[Roll back: one variable change]
    H --> B
    G -->|no| I[Keep watching for a week, then run weekly checks]
```

## Deploy

Run the checkers on the sample data first. They need only Python 3:

```bash
python3 scripts/gcp_iam_audit.py data/iam-policy.sample.json data/service-accounts.sample.json \
  config/baseline.json --today 2026-11-25
python3 scripts/gcp_firewall_audit.py data/firewall-rules.sample.json config/baseline.json
python3 scripts/scc_triage.py data/scc-findings.sample.json data/scc-exceptions.sample.json \
  config/baseline.json --today 2026-11-25
```

Each one exits 1 because the sample data contains deliberate problems. The `--today` option fixes the clock so the output repeats.

Then check a real project. This only reads:

```bash
./scripts/collect-gcp-exports.sh PROJECT_ID ./exports
python3 scripts/gcp_iam_audit.py exports/iam-policy.json exports/service-accounts.json config/baseline.json
python3 scripts/gcp_firewall_audit.py exports/firewall-rules.json config/baseline.json
```

### Deploy with Terraform

Use a lab project. A default apply creates the VPC, tier subnets, firewall rules, service accounts, private DNS, audit logging and a Cloud Run service with internal only ingress. It creates no load balancer, no GKE cluster, no organisation policies, no perimeter and no alerts until you set the value that switches each one on.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values, never commit this file
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

| To switch on | Set | What you need |
|---|---|---|
| Change alerts | `alert_email` | Nothing extra |
| Load balancer with Cloud Armor | `lb_domain` | A domain you control, to point at `load_balancer_ip` |
| Project organisation policies | `enforce_org_policies = true` | The Organization Policy Administrator role |
| VPC Service Controls perimeter | `access_policy_id` | An organisation access policy and Access Context Manager Admin |
| GKE Autopilot | `enable_gke = true` | Cost: the cluster bills while it exists |
| Read only access for reviewers | `security_reviewer_members` | Group addresses |

Production behaviour is the default wherever it cannot break a lab: no public Cloud Run invoker, audit logs on, flow logs on, deny by default networking, private GKE nodes and control plane, workload identity, and a perimeter that dry runs first. Three settings are left in their lab-safe position on purpose and are listed in the design decisions: Cloud Armor in preview, the audit bucket unlocked and organisation policies off.

The default egress rules allow only the Google API virtual IPs and the VPC itself. A VM in a tier subnet cannot reach the internet until you add an egress path, such as Cloud NAT with an allow rule.

Through GitHub Actions: run the `terraform-deploy` workflow with stack `P16_GCP_SECURITY`. It needs the Google workload identity provider and service account variables from the repository set up. The repository CI runs `terraform fmt` and `terraform validate` on this stack on every change. See `docs/terraform-workflow.md` at the repository root.

Security Command Center notifications are an organisation setting and live in a script rather than in Terraform:

```bash
./scripts/enable-scc-notifications.sh ORGANIZATION_ID PROJECT_ID        # prints the commands only
./scripts/enable-scc-notifications.sh ORGANIZATION_ID PROJECT_ID no     # runs them
```

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 16: Assess and set the baseline, Fix exposure first, Deploy the baseline in a lab, Turn on alerts and triage, Add edge and perimeter in dry run, Enforce and run it as a control" width="100%"></p>

#### Step 1. Assess and set the baseline

Follow `runbooks/01-assess-and-baseline.md`. Export the read-only data, edit `config/baseline.json` to your own domains, break-glass group, sensitive ports and fix times, then run the three checkers.

```bash
./scripts/collect-gcp-exports.sh PROJECT_ID ./exports
python3 scripts/gcp_iam_audit.py exports/iam-policy.json exports/service-accounts.json config/baseline.json
python3 scripts/gcp_firewall_audit.py exports/firewall-rules.json config/baseline.json
```

**Done when:** every finding has an owner and a date in `templates/review-record.md`.

#### Step 2. Fix exposure first

Work the findings in order of exposure: public IAM members, internet-facing admin ports, then Owner and Editor grants and user-managed keys. Follow `runbooks/02-iam-least-privilege.md`, and disable a key for a week before deleting it.

```bash
gcloud iam service-accounts keys disable KEY_ID --iam-account SA_EMAIL
```

**Done when:** `gcp_iam_audit.py` and `gcp_firewall_audit.py` exit 0, or each remaining finding has a recorded exception with an expiry.

#### Step 3. Deploy the baseline in a lab

Set the project ID and prefix in a copy of `terraform.tfvars.example`, then plan and apply in a lab project. Optional pieces such as the load balancer, GKE, org policies and the perimeter stay off until their value is set.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

**Done when:** the apply succeeds and `gcloud compute firewall-rules list` shows the deny rules and the tier rules.

#### Step 4. Turn on alerts and triage

Set `alert_email` so IAM, firewall, key and org policy changes raise an alert, send high and critical findings to a topic with `scripts/enable-scc-notifications.sh`, and rank the queue with `scripts/scc_triage.py` as in `runbooks/04-scc-triage.md`.

```bash
python3 scripts/scc_triage.py scc-findings.json data/scc-exceptions.sample.json config/baseline.json
```

**Done when:** a test firewall change raises an alert and the triage queue has an owner on every row.

#### Step 5. Add edge and perimeter in dry run

Set `lb_domain` to put Cloud Armor in front of Cloud Run in preview mode, and set `access_policy_id` to create the perimeter in dry run. Collect matches and violations for two weeks using `queries/cloud-armor-blocked.logging` and `queries/vpc-sc-violations.logging`, and follow runbooks 03 and 05.

**Done when:** a full week shows only unexpected matches, and each expected one has a rule, an exclusion or an ingress or egress rule.

#### Step 6. Enforce and run it as a control

Record each switch in `templates/change-record.md`, then set `armor_preview = false` and `vpcsc_enforce = true`. Keep the rollback to one variable change. Run the three checkers weekly and review the exception register.

**Done when:** a test attack string returns 403, a test request from outside the perimeter is denied, and the weekly review has no unowned finding.

<!-- rollout:end -->

## Verify

Run the three checkers on the sample data. These are the real outputs, with the clock fixed where a date matters.

IAM policy and service account keys:

```text
SEVERITY  CHECK   TARGET                                                             DETAIL
--------  ------  -----------------------------------------------------------------  ------------------------------------------------------------------
CRITICAL  IAM-02  allUsers                                                           holds roles/storage.objectViewer
HIGH      IAM-01  user:former.contractor@fabrikam.example                            holds roles/owner
HIGH      IAM-03  user:former.contractor@fabrikam.example                            domain fabrikam.example is not on the allow list, role roles/owner
HIGH      IAM-06  serviceAccount:000000000000-compute@developer.gserviceaccount.com  default service account holds roles/editor
HIGH      IAM-07  ci-deployer@contoso-lab-000000.iam.gserviceaccount.com             1 user-managed key(s)
HIGH      IAM-07  legacy-batch@contoso-lab-000000.iam.gserviceaccount.com            1 user-managed key(s)
HIGH      IAM-08  legacy-batch@contoso-lab-000000.iam.gserviceaccount.com            key is 268 days old, limit 90
MEDIUM    IAM-01  user:dev.one@contoso.example                                       holds roles/editor
MEDIUM    IAM-05  roles/iam.serviceAccountTokenCreator                               4 members, baseline allows 3
LOW       IAM-04  user:dev.one@contoso.example                                       direct user grant of roles/editor
LOW       IAM-04  user:dev.one@contoso.example                                       direct user grant of roles/iam.serviceAccountTokenCreator
LOW       IAM-04  user:dev.two@contoso.example                                       direct user grant of roles/iam.serviceAccountTokenCreator
LOW       IAM-04  user:former.contractor@fabrikam.example                            direct user grant of roles/owner

13 findings: 1 critical, 6 high, 2 medium, 4 low
```

Firewall rules:

```text
1 disabled rule(s) skipped

SEVERITY  CHECK   TARGET                 DETAIL
--------  ------  ---------------------  ----------------------------------------------
CRITICAL  FW-01   allow-9200-world       open to the internet on sensitive port(s) 9200
CRITICAL  FW-01   allow-rdp-any          open to the internet on sensitive port(s) 3389
CRITICAL  FW-01   default-allow-ssh      open to the internet on sensitive port(s) 22
HIGH      FW-02   default-allow-ssh      rule lives on the default network
MEDIUM    FW-05   allow-app-8080-public  open to the internet on port(s) 8080
LOW       FW-03   default-allow-ssh      firewall logging is off
LOW       FW-04   allow-internal-legacy  applies to every instance in the network
LOW       FW-04   default-allow-ssh      applies to every instance in the network
LOW       NET-01  default                no egress deny rule

9 findings: 3 critical, 1 high, 1 medium, 4 low
```

Security Command Center triage:

```text
SCORE  SEVERITY  CATEGORY                          RESOURCE                                                 AGE          FLAGS
-----  --------  --------------------------------  -------------------------------------------------------  -----------  -----------
120    CRITICAL  PUBLIC_BUCKET_ACL                 contoso-lab-export                                       1d of 3d     EXPOSED
100    HIGH      OPEN_FIREWALL                     allow-rdp-any                                            15d of 14d   EXPOSED SLA
90     HIGH      OPEN_SSH_PORT                     default-allow-ssh                                        5d of 14d    EXPOSED
85     HIGH      Persistence: IAM Anomalous Grant  000000000000                                             1d of 14d    -
75     HIGH      OS_VULNERABILITY                  batch-vm-01                                              7d of 14d    -
50     MEDIUM    SERVICE_ACCOUNT_KEY_NOT_ROTATED   legacy-batch@contoso-lab-000000.iam.gserviceaccount.com  116d of 30d  SLA
50     MEDIUM    WEAK_SSL_POLICY                   legacy-tls                                               71d of 30d   SLA
40     MEDIUM    DEFAULT_SERVICE_ACCOUNT_USED      batch-vm-01                                              24d of 30d   -
10     LOW       FLOW_LOGS_DISABLED                legacy-subnet                                            55d of 90d   -

9 findings to work, 3 past SLA, 1 under a live exception, 2 inactive or muted
  EXCEPTION  PUBLIC_IP_ADDRESS on contoso-web-lb: owner web-platform-team, expires 2026-12-31
  EXPIRED    WEAK_SSL_POLICY on legacy-tls: exception ended 2026-11-01, owner integration-team
```

Every row has a reason. `allUsers` on an object viewer role is the critical exposure. The fabrikam.example contractor is flagged for Owner, for sitting outside the allowed domains and for a direct user grant. The `allow-9200-world` rule opens ports 9000 to 9300, which includes the sensitive port 9200, so the checker expands ranges rather than matching text. The exception for `contoso-web-lb` is live, and the one for `legacy-tls` has expired, so that finding is back in the queue and counts as a breach.

After a lab deploy, check the result in the project:

```bash
gcloud compute firewall-rules list --project PROJECT_ID --format='table(name,direction,priority,disabled)'
gcloud compute networks subnets list --project PROJECT_ID --format='table(name,ipCidrRange,privateIpGoogleAccess)'
gcloud logging sinks list --project PROJECT_ID
gcloud run services describe contoso-app --region europe-west1 --project PROJECT_ID \
  --format='value(metadata.annotations."run.googleapis.com/ingress")'
```

The firewall list should show the deny-all rules at priority 65000, the tier rules at 1000 and no rule on the `default` network. The Cloud Run command should print `internal`. After the apply, run the two audit scripts on a fresh export of the lab project: the firewall check should report nothing worse than the default network if you left it in place, and the IAM check should report only what existed before the deploy, such as the Editor role on the default compute account and your own direct user grants.

## Folder contents

| Path | What it is |
|---|---|
| `terraform/` | Terraform stack: VPC, firewall by identity, IAM, logging and alerts, Cloud Armor, Cloud Run, optional load balancer, GKE, organisation policies and perimeter |
| `config/baseline.json` | The standard the checkers compare against |
| `data/` | Synthetic IAM policy, service accounts, firewall rules, SCC findings and exceptions |
| `scripts/gcp_iam_audit.py` | IAM and service account key checker, exit code 1 on any finding |
| `scripts/gcp_firewall_audit.py` | Firewall rule checker, exit code 1 on any finding |
| `scripts/scc_triage.py` | Finding ranker with fix times and exception expiry, exit code 1 on a breach |
| `scripts/gcplib.py` | Shared helpers for the three checkers |
| `scripts/collect-gcp-exports.sh` | Read-only export of the policy, service accounts, keys and firewall rules |
| `scripts/enable-scc-notifications.sh` | Streams high and critical findings to Pub/Sub, dry run by default |
| `queries/` | Cloud Logging queries and one BigQuery query for changes, violations and Cloud Armor matches |
| `runbooks/` | Assess, IAM, VPC Service Controls, SCC triage, Cloud Armor tuning, GKE and Cloud Run hardening |
| `templates/` | Review record and change record for guardrails |
| `docs/baseline-controls.md` | Each control, where it is set and how to prove it |

## Design decisions

| Decision | Reason |
|---|---|
| Firewall rules name service accounts, not tags | Anyone who can edit an instance can set a tag. A service account needs a separate permission, and the rule follows the workload. |
| Deny by default in both directions, with logging | The implied deny is invisible. An explicit rule produces logs and shows up in the audit. |
| Egress limited to Google APIs and the VPC | A compromised workload cannot call out to the internet. Allow more only when a tier has a reason. |
| Private DNS to a Google API virtual IP | Workloads reach Google APIs without a public path. The restricted address is used once a perimeter exists, because only it works with VPC Service Controls. |
| Guardrails start in dry run or preview | Cloud Armor and the perimeter can block real traffic. Two weeks of logs show what they would hit before they are enforced. |
| Cloud Armor in preview by default | This is the safe order for a first rollout. Production flips `armor_preview` to false after tuning. |
| Audit bucket unlocked by default | A locked retention period cannot be undone, so lock it only after the period is agreed with legal and audit. |
| Optional pieces switch on by value | The load balancer needs a domain, the perimeter needs an organisation policy, and GKE costs money. A lab deploy works without any of them. |
| Organisation policies off by default | They need a role that a project owner does not hold. The tfvars example shows them on for production. |
| Security Command Center in a script, not Terraform | It is organisation level and tier dependent. A project level Terraform stack should not fail because of that. |
| Checkers read exports, not live APIs | They run anywhere, they are testable on sample data and the export is evidence you can keep. |
| Exceptions expire | An exception without a date becomes the permanent state. The triage script puts an expired one back in the queue. |
| Custom read-only audit role | The people and scripts that review a project can read policy and logs and cannot change anything. |

## Checklist

- [ ] Baseline file edited to your domains, break-glass group, sensitive ports and fix times
- [ ] IAM and firewall exports taken and every finding has an owner and a date
- [ ] No public IAM members and no internet-facing admin or database ports
- [ ] No user-managed service account keys, or each one has an exception with an expiry
- [ ] No workload runs as a default service account
- [ ] Default network removed
- [ ] Audit logs on and the retention period agreed before the bucket is locked
- [ ] Alerts tested: a test firewall change reaches the alert channel
- [ ] Cloud Armor tuned over two weeks before preview is turned off
- [ ] Perimeter ran in dry run for two weeks with violations reviewed, and the rollback was tested
- [ ] Security Command Center findings ranked weekly and exceptions reviewed
- [ ] Break-glass access tested before any guardrail is enforced

## Going further

- Move the firewall rules into a hierarchical firewall policy at the organisation or folder level, so every project inherits the deny rules.
- Add Cloud NAT with an allow list for tiers that need package updates, and a Cloud DNS response policy for the domains they may reach.
- Add the allowed policy member domains organisation policy once you have the directory customer ID.
- Replace tag and key checks with the Policy Analyzer and the IAM recommender output as another input to the IAM audit.
- Add Secret Manager with customer-managed keys for the data tier, and a Cloud KMS key ring with separate admin and user roles.
- Write the checker findings into Security Command Center as custom findings, so one queue holds everything.
- Feed the review records and exports into the audit evidence pack (see project 37).
