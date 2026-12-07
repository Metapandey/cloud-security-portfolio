# 4. Convert permanent roles to eligible, one administrator at a time

Goal: remove standing access without leaving a role that nobody can activate.

## Steps

1. Run the plan:

   ```bash
   python3 scripts/conversion_plan.py config/catalog.json exports/admin-accounts.json exports/role-settings.json \
     --assignments exports/entra-assignments.json exports/azure-assignments.json --emit requests
   ```

2. Read the status of every row:
   - **READY**: do it now, in the order printed.
   - **BLOCKED**: fix the account first (runbook 2).
   - **HOLD**: the role has one holder, settings are missing, or the only approver is the same person. Fix that first.
   - **REPLACE**: a workload identity. Change its permission instead (project 23).
3. For the first READY row, replace the placeholder object ID in the request file and send it:

   ```bash
   az rest --method post --url "https://graph.microsoft.com/v1.0/roleManagement/directory/roleEligibilityScheduleRequests" \
     --headers "Content-Type=application/json" --body @requests/01-entra-security-administrator-admin-omar.json
   ```

   For an Azure role, the request is a PUT to `{scope}/providers/Microsoft.Authorization/roleEligibilityScheduleRequests/{new guid}?api-version=2020-10-01` with the file as the body.
4. The administrator activates the role once and does a real task. Record it in `templates/conversion-record.md`.
5. Only then remove the permanent active assignment. Keep the old assignment details in the record for rollback.
6. Take the next row. Never convert two administrators for the same role on the same day.

## Rollback

Create an active assignment again with an end date of seven days, find out why activation failed, and repeat from step 3. The record holds the old values.

## Done when

- `conversion_plan.py` shows no READY row
- The only permanent active assignments left are the two break-glass accounts
