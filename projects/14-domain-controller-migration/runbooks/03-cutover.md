# 03. Promote, move roles, cut over services

Goal: new DCs carry the load, the five FSMO roles sit on them, and DNS, DHCP, time and Group Policy work without the old DCs. Old DCs stay running.

## A. Build and promote the new DCs

1. Build the new servers from your hardened image, patched, in the right site and subnet (create the site and subnet in Active Directory Sites and Services first if missing).
2. Prepare the forest if the new OS needs a newer schema. Run `adprep /forestprep` and `adprep /domainprep` as documented for that release, on the schema master, with a backup taken first. Newer promotion wizards run this for you when the account is in Schema Admins and Enterprise Admins.
3. Promote with the server role wizard or `Install-ADDSDomainController`, as a global catalog and DNS server. Use a separate DSRM password stored in your vault.
4. After each promotion: `dcdiag /v`, `repadmin /replsummary`, and `dfsrmig /getmigrationstate`. Wait until the SYSVOL and NETLOGON shares exist.

## B. Move the FSMO roles

1. Dry run: `scripts/Move-FsmoRoles.ps1 -WhatIf`. It asks every DC for replication failures first and stops if one does not answer.
2. Run it for real. It transfers, it never seizes.
3. Confirm with `netdom query fsmo` and run `python3 scripts/post_cutover_check.py` on a fresh inventory. All five roles must sit on the planned DCs.
4. Set the new PDC emulator to take time from a reliable external source, and let every other DC and member follow the domain hierarchy (see `docs/command-reference.md`).

## C. Move the services

1. DNS: add the new DCs to every client's DNS list. DHCP clients: change scope option 006. Static clients: `scripts/Update-DnsClientServers.ps1 -OldAddress ... -NewAddress ... -WhatIf` then without `-WhatIf`. Check forwarders, conditional forwarders and secondary zones on the new DNS servers.
2. DHCP: `Export-DhcpServer`, then `Import-DhcpServer` on the target (a member server is better than a DC), authorise it in AD, then deactivate the old scopes. Never leave two active servers with the same scope unless they are in a failover relationship.
3. Group Policy: confirm the central store has the ADMX files for the new OS, GPOs apply from a new DC (`gpresult /r`, `Get-GPO -All`), and the GPO backup from step 01 is stored off the DCs.
4. Other roles found by the readiness check (print, certificate authority, NPS, file shares): move them to member servers.
5. Applications: work through the dependency list with each owner. Re-run `queries/old-dc-authentication-traffic.kql` and `queries/ntlm-clients-on-old-dcs.kql` until the old DCs see almost nothing.

## Exit criteria

- All five roles on the new DCs
- Authentication traffic on the old DCs close to zero for at least one week
- Every row in the dependency list closed
- Signed off by each owner
