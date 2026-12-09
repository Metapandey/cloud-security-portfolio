# Lifecycle notes and gotchas

Things that cost time in a lab. Check each one against your own tenant.

- **Licences.** Entitlement management policies and Lifecycle Workflows need Microsoft Entra ID Governance licences. The Learn pages for both say so. Check licence counts before you build for everyone.
- **The HR source is the real dependency.** Workflows trigger on `employeeHireDate`, `employeeLeaveDateTime` and attribute changes. If the HR feed leaves them empty or late, nothing runs. Fix the feed before the workflows.
- **Manager attribute.** The Temporary Access Pass task needs a manager with a mailbox. The manager approval in a policy needs the same. A person with no manager (LG-07) breaks both.
- **Auto-assignment grace period.** A department policy with `removeAccessWhenTargetLeavesAllowedTargets` keeps access for the grace period after the rule stops matching. That is the mover grace. A leaver must not wait for it, which is why the day 0 workflow removes every package at once.
- **Attribute rules use user properties.** The rule on a policy and the scope rule on a workflow use different syntax. Both are rendered, but test each rule against a test user before you trust it.
- **Delete is not for everyone.** The Learn page for the delete task says users with role assignments, and members or owners of role-assignable groups, are not supported. Remove roles through PIM first (project 19).
- **Scheduling off first.** The renderer writes workflows with scheduling off. Run them on demand against a test account, read the result, then render with `--schedule`.
- **Resources are added by hand.** The scripts create packages but do not add groups, sites or application roles to them. Do that per tenant and record it in the package record.
- **Break-glass and service accounts.** Keep them out of every workflow scope rule. They are not people in the HR feed.
