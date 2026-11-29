# 04. Decommission the old DCs

Only after the rollback window has ended and the exit criteria in runbook 03 are met.

1. Run `python3 scripts/post_cutover_check.py` on a fresh inventory. No BLOCKER may remain.
2. Take a final system state backup of the DC you are about to remove and keep it for the retention period in your change record.
3. Shut the DC down for a few days first (a "scream test") if your risk appetite allows it. If something breaks, power it on again, which is a much cleaner rollback than a rebuild.
4. Demote with `Uninstall-ADDSDomainController` (or the role removal wizard), not by deleting the VM. A clean demotion removes its metadata.
5. If a demotion fails or the DC is already gone: remove the metadata (`ntdsutil` metadata cleanup, then delete leftover DNS records, the computer object and the site link entry) and run `repadmin /replsummary`.
6. Remove the old DC from backup jobs, monitoring, firewall rules and the DNS and DHCP settings.
7. When the last old DC is gone, plan the functional level change as its own change with its own rollback note. `post_cutover_check.py` says when it is possible.
8. Update the inventory and close the change record (`templates/cutover-record.md`).
