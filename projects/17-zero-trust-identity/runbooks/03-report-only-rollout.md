# 03. Roll out in report-only mode

Goal: create every policy without anyone being blocked, then learn what enforcement would do.

## Steps

1. **Deploy the stack.** The default state of every policy is `enabledForReportingButNotEnforced`.

   ```bash
   cd terraform
   cp terraform.tfvars.example terraform.tfvars
   terraform init && terraform plan -out tfplan && terraform apply tfplan
   ```

2. **Replay scenarios.** Before real users hit anything, run the planning tool and fix policy design problems:

   ```bash
   python3 scripts/ca_whatif.py exports/ca-policies.json data/scenarios.sample.json
   ```

   Replace the sample scenarios with your own personas and apps. A MISMATCH row means the policy set does not produce the outcome you wrote down.

3. **Wait at least two weeks** so month-end jobs and rarely used apps are seen.

4. **Review results.**

   ```bash
   ./scripts/collect-entra-exports.sh ./exports 14
   python3 scripts/report_only_review.py exports/signins-report-only.json config/baseline.json
   ```

   The KQL equivalents are `queries/report-only-results.kql` and `queries/report-only-failures.kql`.

5. **Fix the cause of each failure.** A legacy client gets replaced or blocked on purpose. A non-compliant device gets enrolled. A service account moves to a workload identity. Do not add exclusions to make a verdict turn green.

## Done when

Every policy you plan to enforce first shows READY, or each failure has an owner and a date.

## Watch for

- Report-only evaluates the sign-ins that happened. A job that runs once a quarter is not in the data.
- Report-only cannot show the effect of a block on a user who stopped signing in because they gave up.
