# 05. Privileged access and workload identity

Goal: remove the standing ways in. Privileged roles become eligible and workloads lose their secrets.

## Privileged access

1. Run `python3 scripts/privilege_check.py exports/role-assignments.json exports/users.json config/baseline.json`.
2. Create a cloud-only admin account for each person who needs a role, in the `ZT-Admin-Accounts` group. Remove roles from day to day accounts.
3. Make the roles eligible in Privileged Identity Management: approval for the top roles, a justification, a short activation window and MFA at activation.
4. Keep Global Administrator to the number in the baseline, plus the break-glass accounts.
5. Run the script again. ZT-13 and ZT-14 should be clear apart from the break-glass accounts.

Terraform does not manage role eligibility in this project. Do it in PIM, or see project 19 for the full design.

## Workload identity

1. Run `python3 scripts/workload_check.py exports/service-principals.json config/baseline.json`.
2. For each app with a secret, pick the replacement in this order: a managed identity (Azure resources), a federated credential (GitHub Actions, Kubernetes, other clouds), a certificate stored in Key Vault.
3. For a pipeline, set `github_repo` in `terraform.tfvars` to create a secretless identity trusted for the production environment only.
4. Give every app two owners. Retire apps without a sign-in for 90 days: disable for a month, then delete.
5. Remove broad permissions such as `Directory.ReadWrite.All`. If the app really needs them, put it behind a Conditional Access policy for workload identities (needs the Workload ID Premium licence) with a location limit.

## Segmentation

Admin accounts, break-glass accounts, employees, contractors, guests and workloads live in separate groups, each with its own policy. The test of segmentation is that the what-if replay shows a different outcome for each persona. See `docs/zero-trust-model.md`.
