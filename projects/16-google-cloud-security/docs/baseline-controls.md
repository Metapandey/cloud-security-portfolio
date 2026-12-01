# Baseline controls

Each row is one control in the baseline, where it is set, and how to prove it. The mapping to frameworks is a starting point for your own control library, not a certification. Check each row against the current version of the framework your auditor uses.

| Area | Control | Set by | Evidence | Typical framework theme |
|---|---|---|---|---|
| Identity | No public IAM members | `gcp_iam_audit.py` IAM-02, org policy `storage.publicAccessPrevention` | Audit output, policy export | Access control, data protection |
| Identity | Owner limited to break-glass | IAM-01 | Policy export | Least privilege, privileged access |
| Identity | No user-managed service account keys | Org policy `iam.disableServiceAccountKeyCreation`, IAM-07, IAM-08 | Policy state, key list | Credential management |
| Identity | Dedicated service account per workload | `terraform/iam.tf`, IAM-06 | Resource list | Least privilege |
| Network | Custom VPC, no default network | FW-02, `terraform/network.tf` | Network list | Network security |
| Network | Deny by default ingress and egress, tier rules by identity | `terraform/network.tf`, FW-01, FW-05, NET-01 | Firewall export | Segmentation |
| Network | No internet-exposed admin ports | FW-01, IAP forwarding | Firewall export | Network security |
| Network | Private Google API access | DNS zone in `terraform/network.tf` | DNS records | Network security |
| Network | WAF, rate limit and DDoS defence at the edge | `terraform/armor.tf` | Policy and logs | Application security |
| Data | Data services inside a perimeter | `terraform/vpcsc.tf` | Perimeter config, violation logs | Data exfiltration control |
| Data | Resource locations limited | Org policy `gcp.resourceLocations` | Policy state | Data residency |
| Logging | Admin and data access audit logs on | `terraform/logging.tf` | Audit config | Audit logging |
| Logging | Audit logs kept for the retention period | Log bucket and sink | Bucket config | Retention |
| Logging | VPC flow logs and firewall logs on | `terraform/network.tf`, FW-03 | Subnet and rule config | Monitoring |
| Monitoring | Alerts on IAM, firewall, key and org policy changes | `terraform/logging.tf` | Alert policies, test alert | Change detection |
| Posture | Findings ranked, owned and fixed on time | `scc_triage.py`, runbook 04 | Triage output, review record | Vulnerability and posture management |
| Workloads | Private GKE, workload identity, internal Cloud Run ingress | `terraform/workloads.tf`, runbook 06 | Describe output | Secure configuration |
