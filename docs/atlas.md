# Architecture atlas

Select a project to open its implementation, or select the decision to enlarge the map. Each map shows two inputs in blue, the control in the center, the resulting evidence in green and the review path in amber.

Run `python walkthrough.py ID` from the [repository root](../README.md#run-the-local-portfolio). Use `python gallery.py` for a browsable, local copy with the actual results. The examples use synthetic data. The deployment sections are separate.

[![AI token budget forecast](../labs/F02-token-ledger/architecture.svg)](../labs/F02-token-ledger)

## Reference exercises

| Project | Decision map | What still needs verification |
|---|---|---|
| [01 · Lighthouse delegation](../projects/01-multi-tenant-onboarding-lighthouse) | [Match subscriptions](../projects/01-multi-tenant-onboarding-lighthouse/architecture.svg) | Verify the provider tenant before treating a subscription as managed. |
| [02 · AKS rollout capacity](../projects/02-aks-platform) | [Calculate headroom](../projects/02-aks-platform/architecture.svg) | Check node capacity and availability zones separately before a drain. |
| [03 · Lakehouse quality](../projects/03-lakehouse-data-platform) | [Clean and deduplicate](../projects/03-lakehouse-data-platform/architecture.svg) | The local SQL calculation omits Delta transaction and Spark partition behavior. |
| [04 · Landing zone readiness](../projects/04-secure-azure-landing-zones) | [Check baseline](../projects/04-secure-azure-landing-zones/architecture.svg) | Confirm inherited policies and firewall routing in the target subscription. |
| [05 · Migration waves](../projects/05-migration-dr-programme) | [Group by dependency](../projects/05-migration-dr-programme/architecture.svg) | Rehearse cutover times and rollback for each dependency group. |
| [06 · Cross-cloud recovery](../projects/06-cross-cloud-dr-aws) | [Compare address space](../projects/06-cross-cloud-dr-aws/architecture.svg) | Network arithmetic cannot confirm VPN readiness or recovery time. |
| [07 · Hybrid addressing](../projects/07-multicloud-hybrid-networking) | [Check range overlap](../projects/07-multicloud-hybrid-networking/architecture.svg) | Validate actual route propagation and asymmetric return paths separately. |
| [08 · Backup coverage](../projects/08-backup-and-dr) | [Compare service tiers](../projects/08-backup-and-dr/architecture.svg) | Use a timed isolated restore to establish recoverability. |
| [09 · Virtual desktop sizing](../projects/09-avd-100-users) | [Calculate peak load](../projects/09-avd-100-users/architecture.svg) | Validate sizing with representative application and profile load. |
| [10 · Tenant provisioning](../projects/10-iac-automation) | [Validate allocation](../projects/10-iac-automation/architecture.svg) | Check mode writes no configuration and makes no cloud changes. |
| [11 · Infrastructure policy](../projects/11-terraform-policy-drift) | [Apply change rules](../projects/11-terraform-policy-drift/architecture.svg) | Review the full plan before approval. Checks cover the named rules only. |
| [12 · Service reliability](../projects/12-cicd-sre-platform) | [Compute burn rates](../projects/12-cicd-sre-platform/architecture.svg) | Hourly samples can hide short spikes. Preserve finer latency measurements. |
| [13 · FinOps ownership](../projects/13-cost-and-finops-programme) | [Attribute spend](../projects/13-cost-and-finops-programme/architecture.svg) | Reconcile the export with billing totals before allocating actual spend. |
| [14 · Directory migration](../projects/14-domain-controller-migration) | [Assess readiness](../projects/14-domain-controller-migration/architecture.svg) | Capture a current replication check before moving operations roles. |
| [15 · SQL modernization](../projects/15-legacy-platform-modernisation) | [Assess compatibility](../projects/15-legacy-platform-modernisation/architecture.svg) | Validate application behavior and restore duration with a rehearsal. |
| [16 · Google Cloud access](../projects/16-google-cloud-security) | [Compare baseline](../projects/16-google-cloud-security/architecture.svg) | Include inherited organization roles in a deployment review. |
| [17 · Zero Trust coverage](../projects/17-zero-trust-identity) | [Measure coverage](../projects/17-zero-trust-identity/architecture.svg) | Confirm policy interactions with report-only sign-in results. |
| [18 · Conditional access](../projects/18-conditional-access-privileged-access) | [Lint decisions](../projects/18-conditional-access-privileged-access/architecture.svg) | Test emergency access exclusions with the identity team. |
| [19 · Privileged access](../projects/19-privileged-access-pim) | [Check eligibility](../projects/19-privileged-access-pim/architecture.svg) | Confirm reviewer independence and collect approval history. |
| [20 · Identity lifecycle](../projects/20-identity-lifecycle-governance) | [Compare lifecycle](../projects/20-identity-lifecycle-governance/architecture.svg) | Reconcile against authoritative HR changes before removal. |
| [21 · Application SSO](../projects/21-sso-app-integration) | [Check registrations](../projects/21-sso-app-integration/architecture.svg) | Validate the actual sign-in and provisioning lifecycle in an isolated tenant. |
| [22 · Risk-based sign-in](../projects/22-risk-based-signin-protection) | [Evaluate policy](../projects/22-risk-based-signin-protection/architecture.svg) | Measure false positives with a representative reporting period. |
| [23 · Workload identity](../projects/23-workload-identity-security) | [Check ownership](../projects/23-workload-identity-security/architecture.svg) | Verify workload cutover before retiring the old identity. |
| [24 · Identity detection](../projects/24-identity-attack-detection-response) | [Correlate timelines](../projects/24-identity-attack-detection-response/architecture.svg) | The replay uses a fixed clock and cannot measure live ingestion delays. |
| [25 · Identity posture](../projects/25-identity-posture-assessment) | [Verify assessment](../projects/25-identity-posture-assessment/architecture.svg) | Revisit weights when tenant scope or control requirements change. |
| [26 · Microsoft 365 baseline](../projects/26-m365-security-baseline) | [Compare controls](../projects/26-m365-security-baseline/architecture.svg) | Confirm collection completeness before interpreting the score. |
| [27 · Sensitivity labels](../projects/27-sensitivity-labels) | [Check label policy](../projects/27-sensitivity-labels/architecture.svg) | Confirm behavior in the relevant Office clients before enforcement. |
| [28 · Data loss prevention](../projects/28-purview-dlp-retention-oversharing) | [Review policy scope](../projects/28-purview-dlp-retention-oversharing/architecture.svg) | Test label conditions and reporting in simulation mode before enforcement. |
| [29 · Copilot exposure](../projects/29-copilot-oversharing-reduction) | [Rank exposure](../projects/29-copilot-oversharing-reduction/architecture.svg) | Verify access changes with site owners before changing sharing. |
| [30 · Health data rollout](../projects/30-hipaa-copilot-rollout) | [Evaluate evidence](../projects/30-hipaa-copilot-rollout/architecture.svg) | A synthetic score cannot establish HIPAA compliance. |
| [46 · AI threat modeling](../projects/46-ai-agent-threat-modeling) | [Score data paths](../projects/46-ai-agent-threat-modeling/architecture.svg) | Use independent review for tool permissions and data handling. |

## Local applications

| Project | Decision map | What still needs verification |
|---|---|---|
| [31 · Mailbox migration](../projects/31-mail-migration) | [Map and deduplicate](../projects/31-mail-migration/architecture.svg) | Verify message counts and archive integrity. Attachments and calendars are out of scope. |
| [32 · Endpoint deployment](../projects/32-endpoint-rollout) | [Select update ring](../projects/32-endpoint-rollout/architecture.svg) | Use a separate pilot and rollback test before deploying a real update. |
| [33 · Trust boundaries](../projects/33-cloud-boundaries) | [Trace protected paths](../projects/33-cloud-boundaries/architecture.svg) | The authored graph cannot establish the state of a live network. |
| [34 · Detection quality](../projects/34-detection-engineering) | [Join events](../projects/34-detection-engineering/architecture.svg) | Recheck results against an independent labeled sample to avoid overfitting. |
| [35 · Remediation planning](../projects/35-remediation-queue) | [Schedule work](../projects/35-remediation-queue/architecture.svg) | Reprioritize using asset criticality when the queue exceeds available slots. |
| [36 · Container posture](../projects/36-container-posture) | [Compare settings](../projects/36-container-posture/architecture.svg) | Check application compatibility and admission policies before applying a patch. |
| [37 · Audit evidence](../projects/37-audit-pack) | [Match evidence](../projects/37-audit-pack/architecture.svg) | Verify artifact origin and reviewer independence separately. |
| [38 · Incident timeline](../projects/38-incident-workflow) | [Replay transitions](../projects/38-incident-workflow/architecture.svg) | The journal records decisions but does not execute containment actions. |
| [39 · Recovery sequencing](../projects/39-trust-rebuild) | [Order release waves](../projects/39-trust-rebuild/architecture.svg) | Validate signed approvals and clean recovery media separately. |
| [40 · Route continuity](../projects/40-route-continuity) | [Choose alternate](../projects/40-route-continuity/architecture.svg) | Vendor diversity alone cannot prove physical circuit diversity. |
| [41 · Firewall operations](../projects/41-firewall-operations) | [Group by rule](../projects/41-firewall-operations/architecture.svg) | Validate sensor clocks and alert ownership before using the SLA results. |
| [42 · Zero Trust sessions](../projects/42-access-policy) | [Check device scope](../projects/42-access-policy/architecture.svg) | The sample consumes supplied claims and does not authenticate a user. |
| [43 · Desktop resilience](../projects/43-avd-continuity) | [Model a zone loss](../projects/43-avd-continuity/architecture.svg) | Check actual host start times and profile storage failover. |
| [44 · AI workload policy](../projects/44-workload-governance) | [Compare approvals](../projects/44-workload-governance/architecture.svg) | Model approval still needs an owner and periodic re-evaluation. |
| [45 · AI adoption](../projects/45-adoption-planner) | [Allocate capacity](../projects/45-adoption-planner/architecture.svg) | Confirm consent records and current licensing before making assignments. |
| [47 · AI incident monitor](../projects/47-model-monitor) | [Aggregate windows](../projects/47-model-monitor/architecture.svg) | Batch counters cannot explain the content or cause of individual errors. |
| [48 · Model evaluation](../projects/48-guardrail-evaluation) | [Score responses](../projects/48-guardrail-evaluation/architecture.svg) | The small fixture is a regression check. Add held-out cases for quality claims. |
| [49 · AI network policy](../projects/49-ai-network-policy) | [Check private routes](../projects/49-ai-network-policy/architecture.svg) | Verify actual DNS resolution and egress enforcement separately. |
| [50 · Grounded summaries](../projects/50-foundry-client) | [Check grounding](../projects/50-foundry-client/architecture.svg) | The adapter uses recorded text. It never calls a hosted model. |
| [51 · Scoped retrieval](../projects/51-grounded-agent) | [Rank allowed text](../projects/51-grounded-agent/architecture.svg) | The caller supplies trusted groups. Production identity binding is external. |
| [52 · MCP search](../projects/52-mcp-search) | [Filter before ranking](../projects/52-mcp-search/architecture.svg) | Use one process per principal. Restart when permissions change. |
| [53 · Service desk](../projects/53-service-desk) | [Aggregate in SQLite](../projects/53-service-desk/architecture.svg) | The database lives in memory and the optional viewer binds to loopback. |
| [54 · Configuration drift](../projects/54-configuration-watch) | [Compare properties](../projects/54-configuration-watch/architecture.svg) | The report proposes review only. Apply changes through normal approval. |
| [55 · Checkout review](../projects/55-checkout-events) | [Suppress retries](../projects/55-checkout-events/architecture.svg) | A flagged payment requires human review. No payment processor is connected. |
| [56 · Idle cost review](../projects/56-idle-costs) | [Exclude protected items](../projects/56-idle-costs/architecture.svg) | Confirm dependencies and backup ownership before deleting any asset. |
| [57 · Connectivity triage](../projects/57-network-rbac) | [Trace request](../projects/57-network-rbac/architecture.svg) | Validate runtime identity and route propagation separately. |
| [58 · Static profile](../projects/58-static-resume) | [Render escaped HTML](../projects/58-static-resume/architecture.svg) | Verify destination ownership separately. The renderer never visits a link. |
| [59 · Document questions](../projects/59-pdf-questions) | [Rank passages](../projects/59-pdf-questions/architecture.svg) | Use trusted small text PDFs only. Scanned images require a separate OCR process. |

## Industry applications

| Project | Decision map | What still needs verification |
|---|---|---|
| [A01 · AI gateway](../labs/A01-ai-gateway) | [Apply quota rules](../labs/A01-ai-gateway/architecture.svg) | No real identity token or model endpoint is used by the fixture. |
| [A02 · Model release](../labs/A02-model-release) | [Assess readiness](../labs/A02-model-release/architecture.svg) | Confirm sign-off and evaluation independence outside the sample. |
| [B01 · Bank landing zones](../labs/B01-bank-landing-zone) | [Compare isolation](../labs/B01-bank-landing-zone/architecture.svg) | Check actual network policy and tenancy boundaries independently. |
| [B02 · Payment records](../labs/B02-payment-export) | [Separate records](../labs/B02-payment-export/architecture.svg) | Synthetic classification does not demonstrate PCI compliance. |
| [B03 · Supplier oversight](../labs/B03-bank-oversight) | [Calculate due dates](../labs/B03-bank-oversight/architecture.svg) | Verify the supplier evidence and rehearsal scope before closure. |
| [B04 · Transaction review](../labs/B04-transaction-queue) | [Group by account](../labs/B04-transaction-queue/architecture.svg) | Use analyst adjudication before making a customer decision. |
| [B05 · Ledger recovery](../labs/B05-ledger-recovery) | [Reconcile balances](../labs/B05-ledger-recovery/architecture.svg) | Time objectives alone cannot confirm financial reconciliation. |
| [D01 · Control evidence](../labs/D01-evidence-pipeline) | [Check freshness](../labs/D01-evidence-pipeline/architecture.svg) | Mapped controls require independent assessment before attestation. |
| [D02 · Privacy requests](../labs/D02-privacy-intake) | [Plan response](../labs/D02-privacy-intake/architecture.svg) | Validate identity and jurisdiction outside this sample. |
| [D03 · Data posture](../labs/D03-data-posture) | [Rank exposure](../labs/D03-data-posture/architecture.svg) | Confirm the inventory includes replicas, exports and backups. |
| [D04 · Insider review](../labs/D04-transfer-review) | [Group by day](../labs/D04-transfer-review/architecture.svg) | Volume alone cannot establish intent. Keep actor identities restricted. |
| [F01 · Cloud allocation](../labs/F01-allocation) | [Reconcile charges](../labs/F01-allocation/architecture.svg) | Reconcile currency, credits and tax adjustments before posting costs. |
| [F02 · AI token budgets](../labs/F02-token-ledger) | [Forecast by team](../labs/F02-token-ledger/architecture.svg) | A linear forecast assumes comparable usage for the rest of the period. |
| [F03 · Change economics](../labs/F03-deployment-budget) | [Measure cost delta](../labs/F03-deployment-budget/architecture.svg) | Verify price validity and authorization against the final change. |
| [F04 · AKS chargeback](../labs/F04-aks-ledger) | [Allocate pool costs](../labs/F04-aks-ledger/architecture.svg) | Account for idle capacity and equal measurement intervals. |
| [F05 · Cost recommendations](../labs/F05-rightsizing) | [Rank opportunities](../labs/F05-rightsizing/architecture.svg) | Verify peak demand and commitments before resizing any workload. |
| [F06 · Cost and identity](../labs/F06-cost-correlation) | [Join time windows](../labs/F06-cost-correlation/architecture.svg) | Events close in time do not establish who caused a charge. |
| [I01 · Incident response](../labs/I01-response-desk) | [Check approvals](../labs/I01-response-desk/architecture.svg) | Use separate custodians and verify actual collection records. |
| [I02 · Recovery selection](../labs/I02-recovery-vault) | [Choose eligible copy](../labs/I02-recovery-vault/architecture.svg) | Test recovered data integrity before allowing service traffic. |
| [I03 · AI incident triage](../labs/I03-ai-triage) | [Compare versions](../labs/I03-ai-triage/architecture.svg) | Use comparable traffic groups before attributing a regression to a release. |
| [L01 · Legal preservation](../labs/L01-hold-manifest) | [Verify hold coverage](../labs/L01-hold-manifest/architecture.svg) | Counsel must confirm the scope and preservation acknowledgement. |
| [L02 · Matter workspace](../labs/L02-matter-acl) | [Compare recipients](../labs/L02-matter-acl/architecture.svg) | Confirm ethical walls and inherited access with the matter owner. |
| [L03 · Legal research](../labs/L03-matter-research) | [Filter and rank](../labs/L03-matter-research/architecture.svg) | The draft requires legal review and does not verify legal authority. |
| [L04 · Records disposal](../labs/L04-disposition) | [Check preservation](../labs/L04-disposition/architecture.svg) | No records are deleted. Obtain disposition authorization separately. |
