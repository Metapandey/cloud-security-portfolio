# 02. AKS platform for customer workloads

A private AKS platform that several customers can share safely. The cluster sits in a spoke, all egress goes through a hub firewall, each customer gets an isolated namespace, and access runs through Entra ID.

All IDs, names and address ranges here are placeholders. Nothing comes from a real customer. The Terraform passes `terraform fmt` and `terraform validate` in this repository's GitHub Actions workflow (see `docs/terraform-workflow.md` at the repository root), but it has not been planned or applied against a real subscription.

## Overview

Teams that run many applications, or host applications for many customers, need a shared Kubernetes platform that is secure by default. A cluster per app is costly and hard to patch, and an open cluster lets one tenant affect another or send data anywhere. This project is a standard AKS platform: private by default, all traffic out through a firewall, access through Entra ID, and a clear boundary per customer.

### At a glance

| | |
|---|---|
| **Scenario** | Several teams or customers need Kubernetes, and one cluster each is too costly and too hard to keep patched. |
| **Use it when** | You host containerised apps for more than one team or customer and need private networking, controlled egress and Entra ID access. |
| **Look elsewhere when** | You run one or two simple web apps (App Service or Container Apps is cheaper to run), or tenants need hard isolation (give them separate clusters). |
| **You get** | Terraform for a spoke, a private AKS cluster and a registry, plus namespace manifests for onboarding a customer. |
| **Main tools** | AKS, Azure CNI, Azure Firewall, Entra ID, workload identity, Defender for Containers, Terraform |
| **Effort** | A day for the platform in a lab, under an hour per new customer namespace. |

## Where it is used

- Managed services providers hosting customer workloads on a shared platform
- Regulated environments (banking, finance, healthcare) that need a private API server, controlled egress and auditable access
- Internal platform teams offering Kubernetes to several product teams, with separate dev, test and prod

## My work on this

This folder is a generic rebuild. The platforms it comes from were designed and run for customer workloads, and the pattern was reused across 5+ customers:

- Designed private AKS clusters in hub and spoke with Azure Firewall egress and private endpoints
- Separated dev, test and prod, and isolated each customer in a namespace with Entra group RBAC
- Delivered workloads with Helm, ingress, horizontal pod and cluster autoscaling and GitOps style delivery, and moved containerised workloads through Azure DevOps release pipelines with Azure Container Registry
- Used Azure CNI, workload identity, Key Vault secrets, Defender for Containers and Azure Policy for security
- Monitored with Container Insights, Prometheus and Grafana, and planned the version upgrades

Not in this folder: Helm charts, the GitOps setup, the ingress controller and Prometheus and Grafana. They are listed under Going further.

## What it builds

- A spoke virtual network with an AKS subnet, an NSG and a route table that sends `0.0.0.0/0` to the hub firewall
- A private AKS cluster with Azure CNI, Azure network policy, zones, autoscaling, and separate system and user node pools
- Entra ID sign-in with Azure RBAC for Kubernetes, and local accounts turned off
- Workload identity (OIDC issuer) so pods reach Azure resources without secrets
- Azure Policy, Defender for Containers, Container Insights and the Key Vault secrets provider
- A container registry with `AcrPull` granted to the kubelet identity
- Kubernetes manifests for a per-customer namespace and a sample workload

## Architecture

```mermaid
flowchart LR
    Dev[Engineers via Entra ID] -->|private endpoint or VPN| API[AKS API server<br/>private]
    subgraph Spoke[Spoke VNet, one per environment]
      subgraph AKS[AKS cluster]
        SYS[System pool]
        USR[User pool]
        NS1[Namespace: customer A]
        NS2[Namespace: customer B]
      end
      RT[Route table 0.0.0.0/0]
    end
    USR --> RT --> FW[Hub firewall<br/>egress inspection]
    FW --> Net[(Internet allow list)]
    AKS --> ACR[Container registry]
    AKS --> LAW[Log Analytics<br/>Container Insights and Defender]
```

## Environments

Run one copy of the Terraform stack per environment (`dev`, `test`, `prod`) with its own variables and state. Environments never share a cluster. Promote the same manifests from dev to test to prod.

## Deploy the cluster

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values
terraform init
terraform validate
terraform plan -out tfplan
terraform apply tfplan
```

Prerequisites: a hub with a firewall, an Entra group for cluster admins, and a way to reach the private API server (a jump host, VPN or pipeline agent inside the network).

## Onboard a customer

1. Copy `k8s/tenant-namespace.yaml` and replace `contoso` with the customer short name.
2. Apply it: `kubectl apply -f tenant-namespace.yaml`
3. Give the customer's Entra group access to the namespace only:

```bash
az role assignment create \
  --assignee-object-id <entra-group-object-id> \
  --assignee-principal-type Group \
  --role "Azure Kubernetes Service RBAC Writer" \
  --scope "$(az aks show -g <rg> -n <cluster> --query id -o tsv)/namespaces/<customer>"
```

4. Create a federated credential so the namespace service account can use a managed identity:

```bash
az identity federated-credential create \
  --name contoso-app \
  --identity-name <managed-identity> \
  --resource-group <rg> \
  --issuer "$(terraform output -raw oidc_issuer_url)" \
  --subject system:serviceaccount:contoso:contoso-app \
  --audiences api://AzureADTokenExchange
```

5. Put the identity client ID into the service account annotation, then deploy workloads.

### Run it through the shared Terraform workflow

This project is Terraform first, so the steps above already use it.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values, never commit this file
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

Through GitHub Actions: run the `terraform-deploy` workflow with stack `P02_AKS`. It plans with OIDC and remote state, checks the plan against the project 11 policy rules, and applies the saved plan only after a reviewer approves. The repository CI runs `terraform fmt` and `terraform validate` on this stack on every change. See `docs/terraform-workflow.md` at the repository root.

## Verify

```bash
az aks get-credentials -g <rg> -n <cluster>
kubectl get nodes
kubectl get networkpolicy -n contoso
kubectl auth can-i create pods -n contoso                 # as a customer user: yes
kubectl auth can-i create pods -n another-customer        # as a customer user: no
kubectl run test --rm -it --image=busybox -n contoso -- wget -qO- https://example.com   # blocked by default-deny
```

## Design decisions

| Decision | Reason |
|---|---|
| Private cluster | The API server has no public address. Reach it from inside the network. |
| `outbound_type = userDefinedRouting` | Every packet that leaves goes through the firewall, so egress can be inspected and allow-listed. |
| Local accounts disabled, Azure RBAC | Access follows Entra groups and can be reviewed and removed centrally. |
| One namespace per customer with quota, limits and default-deny | Limits the effect of one tenant on another. Namespaces are a soft boundary, so move tenants with strict isolation needs to their own cluster. |
| System and user pools | Customer workloads cannot starve cluster components. |
| Workload identity | Pods get short-lived tokens. No secrets in manifests. |
| Patch auto-upgrade only | Security patches land without effort. Minor upgrades are tested in dev and test first. |
| One stack per environment | Blast radius of a bad change stays within one environment. |

## Checklist

- [ ] Hub firewall has an application rule set for AKS required endpoints
- [ ] Hub side of the VNet peering created
- [ ] Admin group exists and has an owner
- [ ] Private access path to the API server tested
- [ ] Namespace, quota and network policies applied per customer
- [ ] Defender for Containers and Container Insights showing data
- [ ] Upgrade runbook agreed: dev, then test, then prod

## Going further

- Add a private endpoint and private DNS zone for the registry, then set `acr_public_network_access_enabled = false`.
- Add GitOps delivery (Flux or Argo CD) so cluster state comes from a repository.
- Add an ingress controller with a web application firewall in front of it.
- Add Prometheus and Grafana for metrics beyond Container Insights.
- Write a node image and Kubernetes minor-version upgrade runbook with a rollback plan.
