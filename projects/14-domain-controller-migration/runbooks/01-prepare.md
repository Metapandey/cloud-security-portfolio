# 01. Prepare

Goal: know exactly what you have, fix what is broken, and be able to go back before anything changes.

## Steps

1. Export the inventory: `scripts/Get-DcInventory.ps1 -OutFile dc-inventory.csv`. If it warns that a DC could not be read fully, fix access to that DC and run it again. The readiness check blocks on it.
2. Run `python3 scripts/dc_readiness.py dc-inventory.csv config/target.json <now>`. Every BLOCKER must be cleared. Warnings need an owner and a date.
3. Find what points at the old DCs. Fill `data/dependencies.sample.csv` (copy it) from DHCP scope options, static DNS settings, application configs, firewall rules and the queries in `queries/`. Run `scripts/dependency_report.py`. Every row needs an owner.
4. Check the health of the forest with the commands in `docs/command-reference.md`: replication summary, DNS test, SYSVOL state, time source.
5. Take backups that you have proven you can restore: a system state backup of at least two DCs per domain, and a backup of every GPO (`Backup-GPO -All -Path <folder>`), plus the DHCP export (`Export-DhcpServer`).
6. Decide the rollback window (for example 14 days) and write it in the change record.
7. Agree the change record with the owners from step 3 (`templates/change-plan.md`).

## Rules that prevent the worst failures

- Do not restore or revert a DC from a VM snapshot unless the hypervisor supports VM-GenerationID. A wrong restore causes a USN rollback and the DC must be rebuilt.
- Do not start while replication is failing. A new DC added to a broken forest copies the breakage.
- Keep at least one old DC per domain fully working until the end of the rollback window.
- Move one thing at a time and re-run the health checks between moves.

## Exit criteria

- Zero blockers in the readiness report
- Backups taken and one restore proven in a lab
- Dependency list with an owner on every row
- Change record approved
