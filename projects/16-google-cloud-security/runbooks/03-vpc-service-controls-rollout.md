# 03. Roll out VPC Service Controls

Goal: put a perimeter around data services so a stolen credential or an overshared bucket cannot send data outside the project, without blocking legitimate traffic.

VPC Service Controls (VPC-SC) works at the organisation level. You need an access policy and the Access Context Manager Admin role. The Terraform in `terraform/vpcsc.tf` creates one perimeter, in dry run, when `access_policy_id` is set.

## Steps

1. **Pick the scope.** One production project and its data services first. List the services in `vpcsc_restricted_services`. Add only services you can test.

2. **Create the perimeter in dry run.**

   ```bash
   terraform apply -var access_policy_id=ACCESS_POLICY_NUMBER
   ```

3. **Collect violations for two weeks, covering a month end if you have one.**

   ```bash
   gcloud logging read "$(grep -v '^--' queries/vpc-sc-violations.logging)" --project PROJECT_ID --freshness 14d --format json
   ```

4. **Classify each violation.**
   - Expected user or service from outside: add an ingress rule for that identity and source.
   - Expected call to a service outside the perimeter: add an egress rule for that destination.
   - Unexpected: this is the control working. Raise it as a security question.

5. **Repeat steps 3 and 4 until a full week shows only unexpected entries.**

6. **Enforce.** Set `vpcsc_enforce = true`, apply, and watch the next hour of logs with the same query on the enforced log type. Keep the break-glass path in mind: an access level for the admin network, tested before you enforce.

## Rollback

Set `vpcsc_enforce = false` and apply. The perimeter returns to dry run within minutes. Do this first, then investigate.

## Done when

The perimeter is enforced, a test request from outside it is denied, and a normal user journey still works.
