# 5. PIM eligible assignments and access reviews

Goal: nobody holds a privileged role all day. Administrators activate a role when they need it, with a reason, and someone checks the list on a schedule.

## Steps

1. Create a dedicated cloud-only admin account for each administrator (prefix `admin.` in this example). No mailbox, no licence beyond what the role needs.
2. For each privileged role, set the activation rules:
   - Tier 0 roles (Global Administrator, Privileged Role Administrator, Conditional Access Administrator): approval, two or more approvers, MFA, justification, a ticket reference, 4 hours at most.
   - Other privileged roles: MFA and justification, 8 hours at most.
3. Convert permanent active assignments to eligible. Keep the two break-glass accounts as permanent Global Administrators.
4. Create a recurring access review for every privileged role, with two reviewers and auto apply on completion.
5. Export assignments, role settings and review definitions through Microsoft Graph (the `roleManagement/directory/roleEligibilitySchedules` and `roleAssignmentSchedules` endpoints and the role management policies) and check them:

   ```bash
   python3 scripts/pim_check.py exports/pim-assignments.json exports/pim-role-settings.json exports/access-reviews.json config/baseline.json
   ```

6. Sign in as an eligible administrator and activate a role once before you remove the permanent assignment. Never remove the last working path to a role.

## Avoiding admin lockout

- Two approvers minimum on any role that needs approval, so one absence cannot block a fix (`PIM-09`).
- Convert one administrator at a time, and test activation before the next.
- Keep the Conditional Access admin policy (`CA-18-03`) in report-only until each administrator has registered a phishing-resistant method.

## Done when

- `pim_check.py` shows no critical or high finding
- Every privileged role has a review with a completion date inside its frequency
