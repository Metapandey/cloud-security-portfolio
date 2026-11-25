# Microsoft 365 backup and restore

## Scope

Exchange Online mailboxes, SharePoint sites, OneDrive accounts and Teams data, protected by a third party or Microsoft backup service, with its own retention (see tier `m365`). The tenant admin accounts must not be the only way to reach the backup.

## Set up checklist

- [ ] Service connected to the tenant with an account that holds only the roles the backup product asks for
- [ ] All users, shared mailboxes, sites and Teams included by default, with new objects added automatically
- [ ] Backup admin accounts protected with MFA and kept apart from the tenant admin accounts
- [ ] Retention matches the tier and any legal hold rules
- [ ] Alerts for failed backups go to the monitored queue

## Restore scenarios

| Scenario | First choice |
|---|---|
| User deleted a few mails | Native recoverable items, then backup if past the window |
| User deleted a file or site | Recycle bin first, then backup restore to original or alternate location |
| Ransomware or mass deletion in OneDrive or SharePoint | Restore to a point before the event, to an alternate location first, then reconcile |
| Compromised account wiped a mailbox | Contain the account first (disable, revoke sessions), then restore |
| Leaver data needed after licence removal | Restore from backup into a shared mailbox or archive location |

## Rules

- Contain first, restore second. Restoring into a tenant where the attacker still has access repeats the loss.
- Restore to an alternate location, check, then move or copy back.
- Record the request time, the restore end time and the number of items for each restore.
