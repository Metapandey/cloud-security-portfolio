# 1. Inventory and classify

Goal: one list of every app registration, service principal and managed identity, with an owner, a host and a credential form for each.

1. Export the registrations. Needs `Application.Read.All` and `AuditLog.Read.All`, and sends GET requests only:

   ```bash
   ./scripts/export-workload-identities.sh exports
   python3 scripts/normalise_export.py exports exports/apps.json
   ```

2. Tag each app registration with where it runs, because Graph does not know: `host:azure-functions`, `host:github-actions`, `host:on-premises` and so on. Add `multitenant-approved` where a multi-tenant audience is accepted. Untagged apps show as `unknown`, which is itself a finding to chase.
3. Run the audit and read the HIGH rows first:

   ```bash
   python3 scripts/audit_workload_identities.py config/workload-standard.json exports/apps.json
   ```

4. Export the managed identities from Azure Resource Graph or the portal into the shape of `data/managed-identities.sample.json` and add `--managed-identities` to the audit.
5. For every app, fill in `templates/workload-identity-register-entry.md` as you learn the owner and purpose.

Done when every app has an owner, a host tag and a credential form, and the first audit is saved as the baseline.
