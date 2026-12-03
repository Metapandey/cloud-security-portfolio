# 06. Enforce and operate

Goal: turn policies on one at a time, with a rollback, and keep them healthy.

## Enforcement order

1. CA001 block legacy authentication, after the last legacy client is gone or accepted as an exception.
2. CA003 MFA for employees, then CA004 MFA for guests.
3. CA002 phishing-resistant MFA for admins, after every admin has registered a FIDO2 key or passkey and the break-glass test passed.
4. CA005 limited session for unmanaged browsers, then CA006 compliant device for native apps.
5. CA007 security info registration, then CA008 and CA009 if you have P2.

## One policy at a time

1. Fill `templates/policy-change-record.md`. Include the rollback.
2. Pick a window when the service desk is staffed, not a Friday afternoon.
3. Change one value in `terraform.tfvars`:

   ```hcl
   state_overrides = { CA001 = "enabled" }
   ```

4. Plan, review the plan, apply.
5. Watch sign-in failures for the first hour and confirm the break-glass sign-in alert did not fire.
6. Rollback is the same variable set back to `enabledForReportingButNotEnforced`.

## Operate

- Weekly: run `ca_coverage.py`, `privilege_check.py` and `workload_check.py`. Review the exception group and the register.
- Alert on any change to a policy outside a change window with `queries/ca-policy-changes.kql`.
- Every quarter: test the break-glass accounts and re-run the what-if scenarios with any new app or persona.

## Done when

All baseline controls show PASS in `ca_coverage.py`, the weekly review has no unowned finding and the rollback has been used successfully at least once in a lab.
