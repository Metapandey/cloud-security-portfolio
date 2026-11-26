# Drift triage runbook

Drift means the cloud no longer matches the code. Something was changed in the portal, by a script, by another tool or by Azure itself. The nightly job finds it. This runbook decides what happens next.

## Rules

1. Nothing is fixed automatically. A refresh-only plan only reads.
2. Every drifted item gets one decision: **adopt** (the change was right, put it in code) or **revert** (the change was wrong, apply the code).
3. Both paths go through a pull request with the policy check. A revert is an apply of reviewed code, not a portal click.

## Triage order

| Risk | Example | Target time |
|---|---|---|
| HIGH | Public network access turned on, NSG rule opened, Key Vault deleted | Same working day |
| MEDIUM | SKU, size or a setting that is not security related | Within the week |
| LOW | Tags only | Next tag clean up |

## Steps for each item

1. Find who made the change: Activity Log for the resource, filtered on write and delete operations in the drift window.
2. Ask the person or team why. Record the answer in the issue.
3. If the change weakens security and has no approved reason, treat it as an incident: revert first, investigate second.
4. Adopt: update the module input or variable file, open a pull request, let the policy check run, merge, confirm the next drift run is clean.
5. Revert: open a pull request that touches nothing (or re-run the pipeline on main), approve the plan that shows the revert, apply, confirm the next drift run is clean.
6. If the resource was deleted, decide whether it should exist. Restore from soft delete where possible (Key Vault and storage keep deleted items) before re-creating it.

## Stop it happening again

- Remove standing write access in the portal for production (see project 19 for just-in-time access).
- Add an Azure Policy deny for the setting that drifted, so the portal also refuses it.
- If a tool keeps changing tags, add `lifecycle { ignore_changes = [tags["that-key"]] }` only with a comment explaining which tool owns that tag.
