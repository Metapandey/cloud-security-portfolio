# 6. Guardrails and weekly review

Goal: new apps arrive in the right shape, and drift shows up within a week.

1. Set the tenant app management policy so new secrets have a maximum life. Dry run first:

   ```bash
   ./scripts/apply-policy.sh policies/app-management-policy.json
   ./scripts/apply-policy.sh policies/app-management-policy.json --apply
   ```

   The policy applies to apps created after the date in the file, so existing apps are left alone while you migrate them.
2. For single-tenant service principals that run from known networks, add `CA-23-01` in report-only with your service principal IDs and trusted location, after filling the placeholders in a copy. Conditional Access for workload identities needs Workload ID Premium licences and does not apply to managed identities.
3. Every week run the audit, the federation check and the migration plan on a fresh export and compare with the last one:

   ```bash
   python3 scripts/audit_workload_identities.py config/workload-standard.json exports/apps.json --managed-identities exports/managed-identities.json
   python3 scripts/federation_check.py config/workload-standard.json exports/apps.json
   ```

4. Read `queries/credential-added.kql`, `queries/app-permission-grants.kql` and `queries/sp-signins-new-ip.kql`. A credential added by a non-owner, a new high privilege grant or a new IP for a known workload goes to the incident process (projects 24 and 38).

Done when the weekly run takes under an hour and every new HIGH finding has an owner and a date.
