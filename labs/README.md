# Industry labs

**[24 working local projects](../docs/local-projects.md)** extend the original single-record examples below. Use `python portfolio.py F02` for the batch token ledger, or `python gallery.py` for linked reports. Each heading links to its matching tool. The original fixtures stay available for the website.

Run decision logic locally with Python 3.10+ and the standard library. Every input is fictional. No sign-in, deployment or paid resource is required. These 24 exercises extend the [numbered implementations](../README.md) at the decision layer. The Azure components in the diagrams describe integration points. Rules operate on normalized fixtures, without connecting to tenants, invoking models, changing accounts or deleting data.

## Reproduce a case

From the repo root run the following commands.

```sh
python labs/evaluate.py all
python labs/evaluate.py L03
python labs/evaluate.py L03 --review
python -m unittest discover -s labs
```

The first command prints a JSON evidence summary for all baseline checks. The third deliberately returns 1. In L03 the matter changes from M12 to M15 while the citation stays the same. A citation alone cannot establish permission. In a real retrieval system filter using authenticated matter membership before retrieval and recheck document permissions before generation. Drop revoked sources and require counsel to review the answer.

To change a case, copy its `sample` object from [catalog.json](catalog.json) to a local JSON file, change values and run `python labs/evaluate.py F02 --input sample.json` for F02. Match the example field names, types and units. Use synthetic aliases only. Exit 0 means the sample met the rule, 1 requires review. Malformed records can raise an error, so treat any nonzero exit as a stop. The lightweight schema is designed for trusted exercises.

## Deployment and verification

1. Start with the local checks above. Open a lab below for its parent implementation, architecture, evidence and failure path.
2. For a sandbox pilot use the linked project's deployment instructions and Terraform or scripts where provided. Review its plan, access scope and current pricing before applying. Isolate the test subscription and set a budget first. The new checks require no Azure resources and add $0 in cloud usage locally.
3. Normalize an **artificial** event into the sample schema. In CI run the test suite and then the relevant check before approval. F03 takes an external monthly estimate, never raw Terraform state. The pilot should run read-only until threshold tuning, rollback and human approval are tested.
4. For F02 multiply input and output thousands by their respective rates, then extrapolate elapsed days to 30. The fixture spends $100 over ten days, projecting $300. The $350 limit passes and the $250 limit alerts. Use one currency and model per record. F05 filters generated recommendations without calling an AI service.
5. Store aggregate measurements, decision, time and reviewer in a restricted evidence store. Avoid prompts, card numbers and document bodies. Replay the adverse fixture after changes. Revert a faulty rule to the prior version and recheck open cases. Tear down any optional sandbox per the parent guide.

### Optional Terraform inputs

Use [bank.tfvars.json](bank.tfvars.json) with project 04 or [forecast.tfvars.json](forecast.tfvars.json) with project 13. From the relevant terraform directory run `terraform init -backend=false` and `terraform validate` for module syntax. For an authorized sandbox only, copy the inputs outside the repository, replace the zero subscription, update the budget month and notification address for project 13, then review `terraform plan -var-file=/path/to/copy.tfvars.json`. Follow the parent backend and authentication instructions. Do not commit state or plans.

Banking starts with management group creation, firewall and paid Defender plans disabled. Model the full isolation boundary in B01 before planning additional infrastructure. Budget thresholds notify rather than cap spending. Model and team tags support allocation. A live plan can include billable storage, logging and networking. These sample variable files have been checked against declared variable names only.

## Evaluation method

Compare controls against the same sample, access scope and time window. Rate evidence as absent (0), documented (1), observed in a test (2) or independently repeated (3). Score unresolved risk as likelihood times impact, each from 1 to 5. In this exercise scores of 15 or higher need escalation. Assign each gap to the listed owner and retest before closure. These are illustrative thresholds, independent of any vendor score or legal determination.

For a defensive Sentinel exercise, review synthetic cloud sign-ins ([T1078.004](https://attack.mitre.org/techniques/T1078/004/)), role additions ([T1098.003](https://attack.mitre.org/techniques/T1098/003/)) and storage reads ([T1530](https://attack.mitre.org/techniques/T1530/)). Count coverage only for a replay with a matching alert. Review legitimate changes as negative controls. I01 checks case handling after detection. No production detection coverage is implied.

## Scenario index

The first five exercises cover AI spend, banking, audit evidence, response and legal AI. Each heading links from the [interactive explorer](https://ayush-pandey-portfolio.pages.dev/labs/). Framework links identify topics for review. Applicability, exceptions, retention periods and legal obligations require independent assessment.

### F02

[Run the full local project](F02-token-ledger)

**AI token budgets**. A legal team needs to see which model is consuming its monthly allowance without retaining prompts.

```mermaid
flowchart LR
    a["APIM token totals"] --> b["Model rate card"] --> c["Budget decision"]
```

Separate input and output usage by team. Compare the forecast with the approved cap before routing more traffic. Test with `python labs/evaluate.py F02 --review`. Change `{"cap": 250}` in the baseline to reproduce the review decision.

**FinOps lead**. Redact prompt bodies, alert the team owner and reduce the output allowance. Retain evidence (usage export and rate history) and rerun the baseline.

[Implementation 13](../projects/13-cost-and-finops-programme) / [FinOps Framework](https://www.finops.org/framework/) / [ISO 42001](https://www.iso.org/standard/42001) / [MITRE ATLAS](https://atlas.mitre.org/)

### B01

[Run the full local project](B01-bank-landing-zone)

**Banking landing zone**. A payments workload shares its management boundary with development.

```mermaid
flowchart LR
    a["Management groups"] --> b["Azure Policy"] --> c["Private workload"]
```

Require isolated environments, private ingress, diagnostic export and independent release approval. Test with `python labs/evaluate.py B01 --review`. Change `{"dev": "ledger"}` in the baseline to reproduce the review decision.

**Platform architect**. Split subscriptions and rerun the policy check before approving the release. Retain evidence (policy results and reviewer record) and rerun the baseline.

[Implementation 04](../projects/04-secure-azure-landing-zones) / [CIS Benchmarks](https://www.cisecurity.org/benchmark/azure) / [Microsoft Cloud Security Benchmark](https://learn.microsoft.com/en-us/security/benchmark/azure/overview) / [Azure CAF](https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/) / [NIST SP 800-207](https://csrc.nist.gov/pubs/sp/800/207/final)

### D01

[Run the full local project](D01-evidence-pipeline)

**Compliance evidence pipeline**. An audit dashboard still marks expired evidence as current.

```mermaid
flowchart LR
    a["Control inventory"] --> b["Evidence register"] --> c["Exception queue"]
```

Track an owner, review age and exception deadline for each control. Escalate overdue or missing records. Test with `python labs/evaluate.py D01 --review`. Change `{"age": 32}` in the baseline to reproduce the review decision.

**Control owner**. Collect fresh evidence, assign an owner and send the exception for review. Retain evidence (dated evidence index) and rerun the baseline.

[Implementation 25](../projects/25-identity-posture-assessment) / [SOC 2](https://www.aicpa-cima.com/topic/audit-assurance/audit-and-assurance-greater-than-soc-2) / [ISO 27001](https://www.iso.org/standard/27001) / [NIST SP 800-53](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) / [CSA CCM](https://cloudsecurityalliance.org/research/cloud-controls-matrix) / [HIPAA](https://www.hhs.gov/hipaa/for-professionals/security/index.html)

### I01

[Run the full local project](I01-response-desk)

**Incident response workflow**. An unusual cloud sign-in is followed by a privileged role assignment.

```mermaid
flowchart LR
    a["Sentinel alert"] --> b["Analyst approval"] --> c["Recovery review"]
```

Require ordered triage, evidence custody, approval, containment and verified recovery before closure. Test with `python labs/evaluate.py I01 --review`. Change `{"events": ["triage", "preserve", "contain", "approve", "recover", "review"]}` in the baseline to reproduce the review decision.

**Incident commander**. Keep the case open, preserve event references and obtain approval before containment. Retain evidence (case history and custody log) and rerun the baseline.

[Implementation 24](../projects/24-identity-attack-detection-response) / [MITRE ATT&CK](https://attack.mitre.org/) / [MITRE D3FEND](https://d3fend.mitre.org/) / [NIST CSF 2.0](https://www.nist.gov/cyberframework) / [CIS Controls](https://www.cisecurity.org/controls)

### L03

[Run the full local project](L03-matter-research)

**Legal AI research assistant**. A lawyer requests a summary from a shared index covering several matters.

```mermaid
flowchart LR
    a["Entra identity"] --> b["Matter filter"] --> c["Cited draft"]
```

Restrict retrieval to authorized matters and release a draft only with matching citations, a budget and human review. Test with `python labs/evaluate.py L03 --review`. Change `{"sources": [["M15", "brief"]]}` in the baseline to reproduce the review decision.

**Matter lead**. Remove out-of-scope sources, regenerate the draft and ask counsel to review citations. Retain evidence (matter ids, source references and review decision) and rerun the baseline.

[Implementation 46](../projects/46-ai-agent-threat-modeling) / [OWASP LLM Top 10](https://genai.owasp.org/llm-top-10/) / [MITRE ATLAS](https://atlas.mitre.org/) / [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) / [ISO 27701](https://www.iso.org/standard/27701)

### A01

[Run the full local project](A01-ai-gateway)

**Zero Trust AI gateway**. A service tries to use an AI endpoint outside its approved model list.

```mermaid
flowchart LR
    a["Managed identity"] --> b["APIM gateway"] --> c["Private model"]
```

Check the audience, caller identity, deployment allowlist, private route and remaining quota for each request. Test with `python labs/evaluate.py A01 --review`. Change `{"model": "unknown"}` in the baseline to reproduce the review decision.

**AI platform lead**. Deny the request and verify identity, network policy and the deployment list. Retain evidence (redacted policy decision) and rerun the baseline.

[Implementation 23](../projects/23-workload-identity-security) / [NIST SP 800-207](https://csrc.nist.gov/pubs/sp/800/207/final) / [OWASP API Top 10](https://owasp.org/www-project-api-security/) / [OWASP Top 10](https://owasp.org/www-project-top-ten/)

### F01

[Run the full local project](F01-allocation)

**Azure cost allocation**. Shared costs hide who owns an overrun.

```mermaid
flowchart LR
    a["Cost export"] --> b["Team ledger"] --> c["Budget review"]
```

Group effective costs by cost centre and keep unassigned spending visible. Test with `python labs/evaluate.py F01 --review`. Change `{"charges": [["", 120], ["legal", 80]]}` in the baseline to reproduce the review decision.

**FinOps lead**. Fix missing ownership tags and reconcile the total against billing. Retain evidence (allocation ledger) and rerun the baseline.

[Implementation 13](../projects/13-cost-and-finops-programme) / [FinOps Framework](https://www.finops.org/framework/) / [Azure Well-Architected](https://learn.microsoft.com/en-us/azure/well-architected/)

### F03

[Run the full local project](F03-deployment-budget)

**Pre-deployment cost gate**. A Terraform change passes security checks but increases recurring cost.

```mermaid
flowchart LR
    a["Plan estimate"] --> b["Delta check"] --> c["Pull request"]
```

Compare proposed monthly cost to the approved baseline and require an independent decision above tolerance. Test with `python labs/evaluate.py F03 --review`. Change `{"proposed": 600}` in the baseline to reproduce the review decision.

**Release manager**. Right-size the proposal or attach a reviewed budget exception. Retain evidence (cost delta and change approval) and rerun the baseline.

[Implementation 11](../projects/11-terraform-policy-drift) / [FinOps Framework](https://www.finops.org/framework/) / [Azure CAF](https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/)

### F04

[Run the full local project](F04-aks-ledger)

**AKS chargeback**. Teams dispute the cost of idle cluster capacity.

```mermaid
flowchart LR
    a["Namespace usage"] --> b["Shared pool"] --> c["Chargeback"]
```

Distribute cluster cost by requested CPU hours and show the remaining idle pool separately. Test with `python labs/evaluate.py F04 --review`. Change `{"hours": {"ops": 50, "data": 45}}` in the baseline to reproduce the review decision.

**AKS owner**. Reconcile capacity and namespace requests before issuing a statement. Retain evidence (namespace ledger) and rerun the baseline.

[Implementation 02](../projects/02-aks-platform) / [FinOps Framework](https://www.finops.org/framework/) / [Azure Well-Architected](https://learn.microsoft.com/en-us/azure/well-architected/)

### F05

[Run the full local project](F05-rightsizing)

**Cost recommendation assistant**. An assistant suggests shutting down a critical workload based only on low CPU.

```mermaid
flowchart LR
    a["Utilization history"] --> b["Safety filter"] --> c["Advisory queue"]
```

Allow only advisory recommendations for idle noncritical resources with an owner and enough observation time. Test with `python labs/evaluate.py F05 --review`. Change `{"critical": true}` in the baseline to reproduce the review decision.

**Service owner**. Exclude critical assets and ask the owner to validate the recommendation. Retain evidence (recommendation and exclusion reason) and rerun the baseline.

[Implementation 13](../projects/13-cost-and-finops-programme) / [FinOps Framework](https://www.finops.org/framework/) / [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework)

### F06

[Run the full local project](F06-cost-correlation)

**Spend and identity correlation**. A spending spike coincides with a risky sign-in in the same subscription.

```mermaid
flowchart LR
    a["Cost anomaly"] --> b["Identity join"] --> c["SOC triage"]
```

Compare spend to baseline and correlate account scope and event time. Treat the match as a lead. Test with `python labs/evaluate.py F06 --review`. Change `{"risky_scope": "lab"}` in the baseline to reproduce the review decision.

**SOC analyst**. Check the change calendar and route the paired records to an analyst. Retain evidence (paired alert timestamps) and rerun the baseline.

[Implementation 24](../projects/24-identity-attack-detection-response) / [MITRE ATT&CK](https://attack.mitre.org/) / [FinOps Framework](https://www.finops.org/framework/)

### B02

[Run the full local project](B02-payment-export)

**Payment data protection**. A payment export may retain card details in a shared workspace.

```mermaid
flowchart LR
    a["Classified export"] --> b["Purview DLP"] --> c["Restricted store"]
```

Check tokenization, prohibited authentication data, export audience and logging before sharing. Test with `python labs/evaluate.py B02 --review`. Change `{"sad_retained": true}` in the baseline to reproduce the review decision.

**Payments owner**. Quarantine the export, remove sensitive fields and rerun DLP. Retain evidence (classification and sharing decision) and rerun the baseline.

[Implementation 28](../projects/28-purview-dlp-retention-oversharing) / [PCI DSS](https://www.pcisecuritystandards.org/standards/PCI-DSS/) / [CIS Controls](https://www.cisecurity.org/controls)

### B03

[Run the full local project](B03-bank-oversight)

**Bank oversight register**. A bank needs to identify gaps in supplier governance before a review.

```mermaid
flowchart LR
    a["Service register"] --> b["Review schedule"] --> c["Risk committee"]
```

Check asset ownership, vendor review dates, continuity exercises and exit arrangements. Test with `python labs/evaluate.py B03 --review`. Change `{"review_due_in": -1}` in the baseline to reproduce the review decision.

**Risk lead**. Record a responsible owner and schedule any overdue reviews. Retain evidence (supplier review register) and rerun the baseline.

[Implementation 04](../projects/04-secure-azure-landing-zones) / [RBI IT governance](https://www.rbi.org.in/Scripts/BS_ViewMasterDirections.aspx?id=12562) / [ISO 27001](https://www.iso.org/standard/27001) / [CSA CCM](https://cloudsecurityalliance.org/research/cloud-controls-matrix)

### B04

[Run the full local project](B04-transaction-queue)

**Transaction fraud triage**. A burst of unusually large transactions needs human review.

```mermaid
flowchart LR
    a["Event stream"] --> b["Velocity window"] --> c["Analyst queue"]
```

Combine transaction count and total amount in a rolling window by customer alias. Test with `python labs/evaluate.py B04 --review`. Change `{"events": [["A", 0, 400], ["A", 2, 400], ["A", 4, 400]]}` in the baseline to reproduce the review decision.

**Fraud analyst**. Refer unusual activity for review and record the disposition before any account action. Retain evidence (window totals and case id) and rerun the baseline.

[Implementation 12](../projects/12-cicd-sre-platform) / [NIST CSF 2.0](https://www.nist.gov/cyberframework) / [OWASP API Top 10](https://owasp.org/www-project-api-security/)

### B05

[Run the full local project](B05-ledger-recovery)

**Bank recovery exercise**. The standby ledger is available but its data may be too old.

```mermaid
flowchart LR
    a["Recovery point"] --> b["Isolated restore"] --> c["Ledger check"]
```

Compare elapsed recovery and data loss against separate targets and verify ledger reconciliation. Test with `python labs/evaluate.py B05 --review`. Change `{"loss_min": 9}` in the baseline to reproduce the review decision.

**Continuity lead**. Repeat the restore with a newer point and reconcile before cutover. Retain evidence (timed recovery exercise) and rerun the baseline.

[Implementation 08](../projects/08-backup-and-dr) / [RBI IT governance](https://www.rbi.org.in/Scripts/BS_ViewMasterDirections.aspx?id=12562) / [Azure Well-Architected](https://learn.microsoft.com/en-us/azure/well-architected/)

### L01

[Run the full local project](L01-hold-manifest)

**eDiscovery and legal hold**. A matter opens while a mailbox and a site are scheduled for cleanup.

```mermaid
flowchart LR
    a["Custodian list"] --> b["Hold scope"] --> c["Preservation review"]
```

Compare every required source with the confirmed hold list before allowing collection to finish. Test with `python labs/evaluate.py L01 --review`. Change `{"confirmed": ["mail"]}` in the baseline to reproduce the review decision.

**Discovery manager**. Pause disposal and reconcile missing custodians and sites with counsel. Retain evidence (hold confirmation register) and rerun the baseline.

[Implementation 28](../projects/28-purview-dlp-retention-oversharing) / [ISO 27001](https://www.iso.org/standard/27001) / [SOC 2](https://www.aicpa-cima.com/topic/audit-assurance/audit-and-assurance-greater-than-soc-2)

### L02

[Run the full local project](L02-matter-acl)

**Confidential matter workspace**. A guest link could expose a privileged document outside the legal team.

```mermaid
flowchart LR
    a["Matter membership"] --> b["Label policy"] --> c["SharePoint access"]
```

Check the recipient against membership, require a restricted label and disable anonymous links. Test with `python labs/evaluate.py L02 --review`. Change `{"anonymous": true}` in the baseline to reproduce the review decision.

**Information owner**. Revoke broad sharing and verify the recipient with the matter owner. Retain evidence (access review and label) and rerun the baseline.

[Implementation 27](../projects/27-sensitivity-labels) / [NIST SP 800-53](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) / [ISO 27701](https://www.iso.org/standard/27701)

### L04

[Run the full local project](L04-disposition)

**Defensible records disposal**. A retention period ends while litigation is still open.

```mermaid
flowchart LR
    a["Retention clock"] --> b["Hold register"] --> c["Disposition review"]
```

Require expiry, no active hold and two distinct approvals before recommending disposal. Test with `python labs/evaluate.py L04 --review`. Change `{"hold": true}` in the baseline to reproduce the review decision.

**Records manager**. Preserve the record and request an authorized disposition review. Retain evidence (disposition record) and rerun the baseline.

[Implementation 28](../projects/28-purview-dlp-retention-oversharing) / [GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng) / [ISO 27701](https://www.iso.org/standard/27701)

### D02

[Run the full local project](D02-privacy-intake)

**Privacy rights intake**. A person requests a copy of data spread across multiple systems.

```mermaid
flowchart LR
    a["Verified intake"] --> b["Data map"] --> c["Privacy review"]
```

Require verified identity, mapped sources, an assigned reviewer and a tracked internal due date. Test with `python labs/evaluate.py D02 --review`. Change `{"reviewed": ["mail"]}` in the baseline to reproduce the review decision.

**Privacy lead**. Verify scope with the privacy lead and reconcile missing sources before release. Retain evidence (request and source register) and rerun the baseline.

[Implementation 28](../projects/28-purview-dlp-retention-oversharing) / [India DPDP](https://www.meity.gov.in/data-protection-framework) / [GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng) / [ISO 27701](https://www.iso.org/standard/27701)

### D03

[Run the full local project](D03-data-posture)

**Data security posture**. Unclassified stores may contain health data with broad permissions.

```mermaid
flowchart LR
    a["Store inventory"] --> b["Exposure ranking"] --> c["Owner queue"]
```

Rank exposure by sensitivity and reach, with extra priority for unclassified stores. Test with `python labs/evaluate.py D03 --review`. Change `{"stores": [["clinic", 3, 3, false]]}` in the baseline to reproduce the review decision.

**Data steward**. Restrict sharing and confirm classification with the data owner. Retain evidence (exposure inventory) and rerun the baseline.

[Implementation 29](../projects/29-copilot-oversharing-reduction) / [HIPAA](https://www.hhs.gov/hipaa/for-professionals/security/index.html) / [Microsoft Cloud Security Benchmark](https://learn.microsoft.com/en-us/security/benchmark/azure/overview) / [CIS Benchmarks](https://www.cisecurity.org/benchmark/azure)

### D04

[Run the full local project](D04-transfer-review)

**Insider risk review**. A bulk transfer of labeled files reaches an unmanaged device.

```mermaid
flowchart LR
    a["DLP signals"] --> b["Privacy filter"] --> c["Reviewer queue"]
```

Combine sensitivity, volume and device trust. Keep aliases in review records and require independent investigation. Test with `python labs/evaluate.py D04 --review`. Change `{"managed": false}` in the baseline to reproduce the review decision.

**Privacy reviewer**. Restrict the export and obtain an authorized review before attributing intent. Retain evidence (pseudonymous transfer summary) and rerun the baseline.

[Implementation 28](../projects/28-purview-dlp-retention-oversharing) / [MITRE ATT&CK](https://attack.mitre.org/) / [ISO 27001](https://www.iso.org/standard/27001)

### I02

[Run the full local project](I02-recovery-vault)

**Ransomware recovery**. An isolated restore must be validated before reconnecting services.

```mermaid
flowchart LR
    a["Immutable copy"] --> b["Isolated restore"] --> c["Release gate"]
```

Require protected backups, an isolated rehearsal, integrity verification and release approval. Test with `python labs/evaluate.py I02 --review`. Change `{"integrity": false}` in the baseline to reproduce the review decision.

**Recovery lead**. Keep recovery isolated and repeat integrity checks using a known good copy. Retain evidence (restore verification report) and rerun the baseline.

[Implementation 08](../projects/08-backup-and-dr) / [NIST CSF 2.0](https://www.nist.gov/cyberframework) / [CIS Controls](https://www.cisecurity.org/controls)

### I03

[Run the full local project](I03-ai-triage)

**AI incident monitoring**. A model starts returning more blocked outputs after a deployment.

```mermaid
flowchart LR
    a["Gateway counters"] --> b["Rate monitor"] --> c["Incident review"]
```

Compare blocked rates against a baseline with a minimum sample size and check for sensitive output flags. Test with `python labs/evaluate.py I03 --review`. Change `{"blocked": 20}` in the baseline to reproduce the review decision.

**AI safety lead**. Pause rollout for review and preserve redacted decision IDs. Retain evidence (model version and aggregate counters) and rerun the baseline.

[Implementation 46](../projects/46-ai-agent-threat-modeling) / [MITRE ATLAS](https://atlas.mitre.org/) / [OWASP LLM Top 10](https://genai.owasp.org/llm-top-10/)

### A02

[Run the full local project](A02-model-release)

**Model risk approval**. A model upgrade improves accuracy but fails a safety evaluation.

```mermaid
flowchart LR
    a["Evaluation suite"] --> b["Risk register"] --> c["Release review"]
```

Require acceptable quality, no unresolved high risks, a rollback version and a named independent reviewer. Test with `python labs/evaluate.py A02 --review`. Change `{"high_risks": 1}` in the baseline to reproduce the review decision.

**Model owner**. Hold the release and rerun failed evaluations before promotion. Retain evidence (evaluation report and decision) and rerun the baseline.

[Implementation 46](../projects/46-ai-agent-threat-modeling) / [ISO 42001](https://www.iso.org/standard/42001) / [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) / [MITRE ATLAS](https://atlas.mitre.org/)
