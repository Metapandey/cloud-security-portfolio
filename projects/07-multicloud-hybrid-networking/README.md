# 07. Multi-cloud hybrid networking

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 07: Multi-cloud hybrid networking. Private, tested links between Azure, AWS, Google Cloud and on-premises" width="100%"></p>

Private connectivity between Azure, AWS, Google Cloud and an on-premises site, with BGP route policy, firewall zones, central logging and tested failover. Azure uses ExpressRoute, AWS uses Direct Connect through a transit gateway, and Google Cloud uses Interconnect.

All names, IDs, IP addresses and ASNs in this folder are placeholders or synthetic, and the link ranges come from documentation address blocks. Nothing here comes from a real customer. The AWS, Google Cloud and Azure Terraform pass `terraform fmt` and `terraform validate` in this repository's GitHub Actions workflow, but have not been planned or applied. The Bicep compiles in this repository's GitHub Actions, but it has not been deployed. The router file has not been loaded on a router. The Python address checker and the shell script were run (the checker against a good and a bad plan, the script against localhost). Test everything in a lab first and expect small provider fixes.

## Overview

Teams that run in more than one cloud still need the sites to talk privately, with predictable latency and no traffic over the public internet. The three providers each offer a private circuit service, but none of them passes routes to the others. This project shows the pieces that make a working design: an address plan with no overlaps, a circuit and gateway in each cloud, a router that joins them and controls routes with BGP, inspection zones, logs in one place, and a failover test that proves it.

### At a glance

| | |
|---|---|
| **Scenario** | Workloads in Azure, AWS and Google Cloud need to talk privately to each other and to on-premises. |
| **Use it when** | You connect two or more clouds over private circuits and need routing that one mistake cannot break. |
| **Look elsewhere when** | Traffic is light and VPN is enough, or one cloud only needs a few public APIs from another. |
| **You get** | An address plan checker, Azure ExpressRoute in Bicep, AWS and Google Cloud in Terraform, a BGP router policy, KQL and failover runbooks. |
| **Main tools** | ExpressRoute, AWS Direct Connect and Transit Gateway, Google Cloud Interconnect, BGP, Bicep, Terraform |
| **Effort** | Weeks end to end because circuits take time to order. The address plan check runs in seconds. |

## Where it is used

- Companies running workloads in Azure, AWS and Google Cloud that need private, low latency links between them
- Banking and finance firms that must keep traffic off the internet and show a tested failover
- Healthcare and legal firms that connect cloud workloads to an on-premises data centre or records system
- Organisations moving between clouds that need both ends connected during the move

## My work on this

This folder is a generic rebuild. The real work, at an earlier employer, covered:

- Extending ExpressRoute to AWS Direct Connect with a Transit Gateway, and to Google Cloud Interconnect
- Designing BGP route policy and firewall zones for the connected clouds
- Sending logs from the network to one central place
- Testing failover before relying on the design

Not in this folder: the colocation or exchange provider setup, the physical cross connects, the Azure Firewall deployment itself (only its subnet), forwarding of AWS and Google logs to a SIEM, and any real address plan. The router file is a policy example in FRRouting syntax, so adapt it to the router or virtual router service you use.

## What it builds

- An address plan and a Python checker that finds overlapping ranges before any circuit is ordered
- Azure: hub VNet, ExpressRoute gateway, ExpressRoute circuit with private peering, optional gateway connection, diagnostics to Log Analytics (Bicep)
- AWS: transit gateway with separate route tables, workload VPC, Direct Connect gateway and association with allowed prefixes, optional transit virtual interface, VPC flow logs (Terraform)
- Google Cloud: VPC, subnet with flow logs, Cloud Router with custom advertised ranges, Partner Interconnect attachment, firewall rule limited to remote ranges (Terraform)
- Router: BGP neighbours, prefix lists, local preference and prefix limits for the three clouds
- KQL queries for circuit health, BGP down alerts, cross-cloud flows and failover timing
- A reachability script, a failover test runbook and a cutover checklist

## Architecture

[![Network plan and CIDR boundaries feed Check range overlap. Output and review paths show Validated routes and Address collision.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 07` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Validate actual route propagation and asymmetric return paths separately.

### Reference design


```mermaid
flowchart LR
    subgraph OnPrem[On-premises 10.0.0.0/16]
      DC[Data centre]
    end
    subgraph Colo[Colocation facility]
      R[Transit router<br/>BGP policy]
    end
    subgraph Azure[Azure hub 10.10.0.0/20]
      ERGW[ExpressRoute gateway]
      FW[Firewall subnet]
      SP[Spokes]
      ERGW --> FW --> SP
    end
    subgraph AWS[AWS 10.20.0.0/16]
      DXGW[Direct Connect gateway]
      TGW[Transit gateway]
      VPC[Workload VPC]
      DXGW --> TGW --> VPC
    end
    subgraph GCP[Google Cloud 10.30.0.0/16]
      CR[Cloud Router]
      GV[Workload VPC]
      CR --> GV
    end
    DC --- R
    R ---|ExpressRoute primary and secondary| ERGW
    R ---|Direct Connect transit VIF| DXGW
    R ---|Partner Interconnect| CR
    Azure -.->|metrics and flow logs| LAW[(Central logs)]
    AWS -.-> LAW
    GCP -.-> LAW
```

## Failover behaviour

```mermaid
sequenceDiagram
    participant A as Azure workload
    participant P as Primary circuit
    participant S as Secondary circuit
    participant R as Transit router
    A->>P: Traffic to on-premises and AWS
    P--xR: Session drops
    R->>R: Withdraw primary routes, local preference 100 now best
    A->>S: Traffic continues over the secondary
    R->>A: Alert from BGP availability query
    P->>R: Session restored
    R->>A: Traffic returns to primary (local preference 200)
```

## Deploy

Check the plan first:

```bash
python3 scripts/validate-addressing.py plan/addressing.json
```

Azure:

```bash
az group create -n rg-hub-network -l westeurope
az deployment group create -g rg-hub-network -f azure/main.bicep -p peeringSharedKey="$BGP_KEY_AZURE"
# After the provider reports the circuit as Provisioned:
az deployment group create -g rg-hub-network -f azure/main.bicep -p deployConnection=true peeringSharedKey="$BGP_KEY_AZURE"
```

Handle circuit activation in a private provider session. Never record activation material in build logs. `BGP_KEY_AZURE` must match the `AZURE` neighbor password in `router/frr-transit.conf`.

AWS:

```bash
cd aws
cp terraform.tfvars.example terraform.tfvars
terraform init && terraform validate && terraform plan -out tfplan && terraform apply tfplan
```

Leave `dx_connection_id` empty until the Direct Connect connection exists and you have accepted it. Pass the BGP key with `TF_VAR_vif_bgp_auth_key`.

Google Cloud:

```bash
cd gcp
terraform init && terraform validate && terraform plan -out tfplan && terraform apply tfplan
```

Give the pairing key to the partner, then enable the attachment once the partner has completed it. Order two attachments in different availability domains for a redundant pair.

Router: adapt `router/frr-transit.conf` to your device, load it on the secondary path first, then the primary.

### Deploy with Terraform

The Azure side is now also in Terraform, next to the AWS (`P07_AWS_TRANSIT`) and Google Cloud (`P07_GCP_INTERCONNECT`) stacks, so all three clouds go through the same workflow. Keep `deploy_connection = false` until the provider reports the circuit as Provisioned. The templates omit activation values from outputs. Protect remote state and use the private partner portal. Hybrid ingress permits TCP 443 on tagged application targets only.

```bash
cd azure/terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values, never commit this file
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

Through GitHub Actions: run the `terraform-deploy` workflow with stack `P07_AZURE_EXPRESSROUTE`. It plans with OIDC and remote state, checks the plan against the project 11 policy rules, and applies the saved plan only after a reviewer approves. The repository CI runs `terraform fmt` and `terraform validate` on this stack on every change. See `docs/terraform-workflow.md` at the repository root.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 07: Check the address plan, Agree routing and zones, Build gateways and order, Bring up BGP and verify, Prove failover, cut over, Monitor the links" width="100%"></p>

#### Step 1. Check the address plan

Collect the real ranges and ASNs for every cloud and on-premises site, with growth space, and put them in the format of `plan/addressing.json`. Run the checker before ordering anything, because an overlap found after the circuits are live is expensive to fix. `docs/addressing-and-asn-plan.md` explains the plan.

```bash
python3 scripts/validate-addressing.py plan/addressing.json
```

**Done when:** the checker exits 0 on the real plan.

#### Step 2. Agree routing and zones

Review `docs/bgp-route-policy.md` and `docs/firewall-zones.md` with the network and security owners. Agree prefix lists in both directions, maximum prefix limits, local preference for the primary and secondary ExpressRoute links, and default deny between zones. Adapt `router/frr-transit.conf` to the real router or virtual router service.

**Done when:** the route policy, prefix limits and firewall zones are approved in writing.

#### Step 3. Build gateways and order

Deploy the Azure hub and circuit from `azure/terraform/` (or `azure/main.bicep`) with `deploy_connection = false`, then the AWS side from `aws/` and Google Cloud from `gcp/`. Give the circuit service key and the pairing key to the providers. Leave `dx_connection_id` empty until the Direct Connect connection exists, and pass the BGP keys with `TF_VAR_vif_bgp_auth_key` (AWS) and `TF_VAR_peering_shared_key` (Azure). Each one must match the neighbor password on the router.

```bash
cd azure/terraform
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

**Done when:** every provider reports the circuit or attachment as provisioned.

#### Step 4. Bring up BGP and verify

Enable the gated connections, then load the router policy on the secondary path first and the primary second. Run the Verify checks from `README.md` for each cloud and the router, and test reachability from a host in each cloud with a `targets.txt` of `name ip port` lines.

```bash
az network express-route show -g rg-hub-network -n contoso-hub-er --query serviceProviderProvisioningState
vtysh -c 'show bgp summary'
./scripts/check-reachability.sh targets.txt
```

**Done when:** all BGP sessions are up, received prefixes match the plan and every target answers.

#### Step 5. Prove failover, cut over

Run the four tests in `runbooks/failover-test.md` and record the loss in seconds for each. Then move workloads with `runbooks/cutover-checklist.md`, which keeps the old path up and has a written rollback. Production changes to the Azure stack go through the `terraform-deploy` workflow with stack `P07_AZURE_EXPRESSROUTE`, which applies only after a reviewer approves.

**Done when:** every failover test meets its agreed loss target and each cutover has a tested rollback.

#### Step 6. Monitor the links

Send logs from all three clouds to the central workspace and deploy the KQL in `queries/`: `bgp-down-alert.kql` routed to on-call, `er-circuit-health.kql`, `cross-cloud-flows.kql` and `failover-timeline.kql` to time each event. Re-run the failover tests on a schedule and log findings with owners and dates.

**Done when:** a test BGP drop raises an alert to on-call and the failover timeline query shows it.

<!-- rollout:end -->

## Verify

```bash
# Azure: circuit state and route table
az network express-route show -g rg-hub-network -n contoso-hub-er --query serviceProviderProvisioningState
az network express-route list-route-tables -g rg-hub-network -n contoso-hub-er --path primary --peering-name AzurePrivatePeering

# AWS: virtual interface and BGP state
aws directconnect describe-virtual-interfaces --query 'virtualInterfaces[].[virtualInterfaceName,virtualInterfaceState,bgpPeers[0].bgpStatus]'

# Google Cloud: attachment and router BGP state
gcloud compute interconnects attachments describe hybrid-attachment-1 --region europe-west1 --format='value(state)'
gcloud compute routers get-status hybrid-router --region europe-west1

# Router: BGP summary and received routes
vtysh -c 'show bgp summary'

# Reachability from a test host in each cloud
./scripts/check-reachability.sh targets.txt
```

`targets.txt` lists one `name ip port` per line. Then run `runbooks/failover-test.md` and record the results. The test is the proof of the design.

## Folder contents

| Path | What it is |
|---|---|
| `azure/terraform/` | Terraform version of the Azure hub, ExpressRoute gateway and circuit |
| `plan/addressing.json` | Synthetic address and ASN plan |
| `scripts/validate-addressing.py` | Overlap checker, exit code 1 on overlap |
| `scripts/check-reachability.sh` | Ping and TCP check against a target list |
| `azure/main.bicep` | Hub, ExpressRoute gateway and circuit, diagnostics |
| `aws/` | Transit gateway, Direct Connect gateway, workload VPC, flow logs |
| `gcp/main.tf` | VPC, Cloud Router, Partner Interconnect attachment |
| `router/frr-transit.conf` | BGP policy for the transit router |
| `queries/` | KQL for circuit health, BGP alerts, flows and failover timing |
| `docs/` | Address plan, BGP route policy, firewall zones and logging |
| `runbooks/` | Failover test and cutover checklist |

## Design decisions

| Decision | Reason |
|---|---|
| A router joins the clouds | The cloud circuit services do not pass routes between each other, so something that sees all three must do it. |
| Prefix lists in both directions | A leak or mistake in one cloud cannot change routing in the others. |
| Two ExpressRoute links with a local preference | Predictable path in normal operation and automatic switch on failure. |
| Separate transit gateway route tables | On-premises and workload routes stay apart and propagation is explicit. |
| Different Amazon side ASNs for the transit gateway and Direct Connect gateway | They must differ, and it makes route tables easier to read. |
| Connection and virtual interface are gated by a variable | They cannot be created until the provider has finished, and a failed apply would block the rest. |
| Cloud Router uses custom advertised ranges | Only the intended subnet is advertised, not every range in the VPC. |
| Keys passed as variables | No BGP key in code or state files committed to the repo. |
| Flow logs and circuit metrics on from the start | Failover and asymmetric path problems are hard to see without them. |

## Checklist

- [ ] Address plan checked, with growth space, no overlaps
- [ ] Redundant circuits in each cloud, ideally in different facilities
- [ ] Prefix lists and maximum prefix limits reviewed
- [ ] Firewall zones agreed and default deny in place
- [ ] Logs from all three clouds reach the central workspace
- [ ] BGP down alert tested and routed to on-call
- [ ] Failover tests run, timed and recorded
- [ ] Rollback written for every cutover

## Going further

- Add BFD for sub-second failure detection where the provider supports it.
- Add Azure Route Server or a virtual WAN hub if you need route exchange with network virtual appliances.
- Deploy the Azure Firewall with a policy, intrusion detection and TLS inspection (see project 41).
- Add private DNS resolution across clouds with forwarders in the shared services zone.
- Add a VPN backup path to each cloud for loss of the circuits.
- Automate the failover tests on a schedule and write the results to a report.
