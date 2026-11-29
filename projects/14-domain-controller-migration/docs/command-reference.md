# Command reference

Health and state checks used before, during and after the migration. Run them from an elevated session on a DC or a management server with RSAT.

| Check | Command | Healthy result |
|---|---|---|
| Replication summary | `repadmin /replsummary` | 0 failures, small largest delta |
| Replication detail | `repadmin /showrepl * /csv` | No error rows |
| Force a sync | `repadmin /syncall /AdeP` | Completes without errors |
| Full DC diagnostics | `dcdiag /v /c /e` | All tests passed per DC |
| DNS health | `dcdiag /test:dns /v /e` | Passed on each DC |
| FSMO holders | `netdom query fsmo` | Five roles, expected DCs |
| SYSVOL mode | `dfsrmig /getglobalstate` | Eliminated |
| SYSVOL state per DC | `dfsrmig /getmigrationstate` | All DCs reached the state |
| Locator test | `nltest /dsgetdc:contoso.local` | Returns a new DC |
| Functional levels | `Get-ADForest \| Select ForestMode` and `Get-ADDomain \| Select DomainMode` | As planned |
| Time | `w32tm /monitor` and `w32tm /query /source` | PDC emulator on an external source, others on the domain |
| GPO backup | `Backup-GPO -All -Path <folder>` | One folder per GPO |
| DHCP export | `Export-DhcpServer -ComputerName <server> -File <file> -Leases` | File created |
| Computers by OS | `Get-ADComputer -Filter {OperatingSystem -like "*Server*"} -Properties OperatingSystem` | Used to find members that depend on old DCs |

Functional level and the minimum level for each new OS differ by release. Check the Microsoft documentation for your target version before the first promotion.
