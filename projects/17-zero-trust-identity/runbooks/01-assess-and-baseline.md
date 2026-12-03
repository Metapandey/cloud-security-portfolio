# 01. Assess the tenant and set the baseline

Goal: know what protects each kind of user today, before you design anything.

## Steps

1. **Export read-only data.** Sign in with `az login` as a reader (Global Reader and Security Reader are enough).

   ```bash
   ./scripts/collect-entra-exports.sh ./exports 14
   ```

2. **Edit the baseline.** Open `config/baseline.json` and set the break-glass group ID, the persona group IDs, the admin roles you consider privileged, and the limits (days in report-only, maximum Global Administrators, secret age).

3. **Run the checkers.**

   ```bash
   python3 scripts/ca_coverage.py exports/ca-policies.json config/baseline.json
   python3 scripts/privilege_check.py exports/role-assignments.json exports/users.json config/baseline.json
   python3 scripts/workload_check.py exports/service-principals.json config/baseline.json
   ```

4. **Record the result.** Copy each finding into `templates/persona-register.md` or a ticket with an owner and a date. Control rows with status GAP come first, then findings marked CRITICAL.

## Done when

Every GAP, PARTIAL and finding has an owner and a date, and the baseline file matches what the business agreed.

## Watch for

- A policy that looks fine but has a long list of excluded users. The exclusion list is part of the policy.
- Policies created by Microsoft security defaults or by an old migration. They still count as policies in the coverage check.
- Tenants without Entra ID P2 cannot use the risk policies. Set `requireRiskPolicies` to false and write down why.
