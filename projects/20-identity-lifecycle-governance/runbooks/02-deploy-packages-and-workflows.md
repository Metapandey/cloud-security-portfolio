# 2. Deploy the catalog, packages and workflows

Goal: create the catalog, access packages, policies and Lifecycle Workflows in a lab tenant, then test each workflow on demand before anything runs on a schedule.

## Before you start

- Microsoft Entra ID Governance licences in the tenant
- An account with the Identity Governance Administrator and Lifecycle Workflows Administrator roles, and consent for `EntitlementManagement.ReadWrite.All` and `LifecycleWorkflows.ReadWrite.All`
- Three groups: approvers, security approvers (package owners for sensitive packages) and fallback reviewers

## Steps

1. Copy the params and put your group IDs in the copy. Never commit it.

   ```bash
   cp config/params.example.json params.json
   python3 scripts/render_lifecycle.py config/lifecycle-standard.json params.json --out build
   ```

   With one person and no groups, add `--lab`. Approval is switched off for the packages that need a group and the build carries a `LAB` marker.
2. Read the dry run. It lists every call in order and calls nothing:

   ```bash
   ./scripts/deploy-lifecycle.sh build
   ```

3. Apply it. The script refuses a build that holds the example IDs and refuses to run twice for the same catalog name:

   ```bash
   az login
   ./scripts/deploy-lifecycle.sh build --apply
   ```

4. Give each group in `package_groups` its access (the SharePoint site, the application role) and record it in the package record. The script has already added the group to its package. If it stops because a group did not appear in the catalog, check that the group exists and that you may manage it. Groups synced from on-premises Active Directory cannot be used.
5. Run each workflow on demand against one test account: joiner, mover, then the three leaver workflows. Check the audit log (`queries/lifecycle-workflow-runs.kql`).
6. Only then render again with `--schedule` and update the workflows.

## Done when

- each package has its group and a test assignment that worked
- a test user with `app-erp-finance` cannot request `app-erp-approver`, and the other way round
- each workflow ran once on demand against a test account, and the result was checked
- no workflow is scheduled until step 6

## Roll back

Delete the workflows first, then the policies, packages and catalog. Remove test assignments before deleting a package.
