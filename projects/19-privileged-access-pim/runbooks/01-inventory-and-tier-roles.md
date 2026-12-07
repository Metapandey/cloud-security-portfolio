# 1. Inventory the roles and set the tiers

Goal: a list of who holds what, in which plane, and a tier for every role you intend to control.

## Steps

1. Export the current state. For Microsoft Entra roles, read active and eligible assignments:

   ```bash
   az rest --method get --url "https://graph.microsoft.com/v1.0/roleManagement/directory/roleAssignmentScheduleInstances?\$expand=principal" > exports/entra-active.json
   az rest --method get --url "https://graph.microsoft.com/v1.0/roleManagement/directory/roleEligibilityScheduleInstances?\$expand=principal" > exports/entra-eligible.json
   ```

   For Azure, list role assignments at each management group and subscription you care about (`az role assignment list --all --include-inherited`), and eligible schedules from the `roleEligibilitySchedules` endpoint of Azure Resource Manager.
2. Turn the exports into the list format used by `data/entra-assignments.sample.json` and `data/azure-assignments.sample.json`. The fields are `principal`, `principalType`, `role`, `plane`, `scope`, `assignmentType`, `permanent` and `endDateTime`.
3. Copy `config/catalog.json`. Put every role you want controlled into `roles`, with a tier:
   - **tier0**: can change who has access or change sign-in policy. Global Administrator, Privileged Role Administrator, Conditional Access Administrator, Owner and User Access Administrator at a root management group.
   - **tier1**: administers a service or a subscription. Exchange, SharePoint, Teams, Intune, Security Administrator, Contributor on a subscription.
   - **tier2**: support roles with a small blast radius.
4. Run the audit and keep the output as the "before" record:

   ```bash
   python3 scripts/pim_audit.py config/catalog.json exports/admin-accounts.json exports/role-settings.json exports/access-reviews.json --assignments exports/entra-assignments.json exports/azure-assignments.json
   ```

## Done when

- Every privileged role in the tenant is in the catalog or is listed as out of scope with a reason
- The "before" audit output is saved with the change record
