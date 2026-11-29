# 05. Rollback

The design is simple: the old DCs keep working until the rollback window ends, so most rollbacks are a transfer back, not a restore. Practice each row in a lab and record the time it took in `templates/cutover-record.md`.

| Stage when it goes wrong | Rollback |
|---|---|
| Before promotion (readiness, SYSVOL migration to Prepared or Redirected) | Stop. For SYSVOL run `dfsrmig /setglobalstate 0`. Nothing else has changed. |
| New DC promoted but unhealthy | Demote it (`Uninstall-ADDSDomainController`), or if it cannot be demoted, force removal and clean up metadata. The old DCs are unaffected. |
| FSMO roles moved and a problem appears | Transfer the roles back with `Move-ADDirectoryServerOperationMasterRole` while the old DC is online. Roles are transferred, never seized, so this is always possible while both sides are alive. |
| DNS or DHCP change breaks clients | Set scope option 006 back and re-point the static clients with `Update-DnsClientServers.ps1` swapped arguments. Re-activate the old DHCP scopes after deactivating the new ones. |
| An app fails against a new DC | Point the app back at the old DC name or address (it is still there), fix the cause, retry. |
| Old DC already demoted and something needs it | Build a new DC. Do not restore a demoted DC from backup. This is the reason for the rollback window and the scream test. |
| A role holder is lost and cannot return | Seize the roles on a healthy DC (`Move-ADDirectoryServerOperationMasterRole -Force` or `ntdsutil`), then the lost DC must never come back online with its old database. Clean its metadata. |

## Rules

- Never bring a lost DC back after its roles were seized, it must be rebuilt.
- Never roll back by reverting a VM snapshot, see runbook 01.
- Decide the rollback trigger before the change window starts (for example "authentication failures above the agreed rate for 30 minutes") so nobody argues at 2 a.m.
