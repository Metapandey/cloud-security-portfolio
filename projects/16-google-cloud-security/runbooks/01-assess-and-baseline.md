# 01. Assess a project and set the baseline

Goal: know what a Google Cloud project looks like today, rank the gaps, and agree the baseline before anything is changed.

## Before you start

- A read only identity. The `securityAuditReader` custom role from `terraform/iam.tf` is enough for every command here.
- The project ID and the organisation ID, if the project sits in one.
- A named owner for the project who can approve changes.

## Steps

1. Export the data. This only reads.

   ```bash
   ./scripts/collect-gcp-exports.sh PROJECT_ID ./exports
   ```

2. Edit `config/baseline.json`: your domains, your break-glass group, your sensitive ports, your fix times.

3. Run the three checks.

   ```bash
   python3 scripts/gcp_iam_audit.py exports/iam-policy.json exports/service-accounts.json config/baseline.json
   python3 scripts/gcp_firewall_audit.py exports/firewall-rules.json config/baseline.json
   ```

4. Export Security Command Center findings for the project and flatten them (see runbook 04), then run `scripts/scc_triage.py`.

5. Put each finding in `templates/review-record.md` with an owner and a date. Critical findings get a same-day owner.

## Order of work

1. Public bindings and internet-facing admin ports (IAM-02, FW-01). These are exposure, not hygiene.
2. Service account keys (IAM-07, IAM-08) and Owner or Editor grants (IAM-01, IAM-06).
3. Logging and alerts, so later changes are visible.
4. Segmentation and egress.
5. Org policies and VPC Service Controls last, because they can break working systems.

## Done when

- Every finding has an owner and a date.
- The baseline file matches what the business agreed, and is kept in version control.
