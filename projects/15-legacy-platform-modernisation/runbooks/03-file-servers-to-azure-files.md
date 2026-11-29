# 03. File servers to Azure Files

1. Plan with `fileshare_check.py`. Fix blockers on the source first: shorten paths over the limit, replace local server groups in ACLs with domain or Entra groups.
2. Deploy the account and share with `bicep/azure-files.bicep`. Pass `privateEndpointSubnetId` and `filePrivateDnsZoneId` in production, which turns public access off. Without them the account is reachable from the internet and is only for a lab.
3. Join the storage account to the identity source you use for SMB (on premises AD DS, Entra Domain Services or Entra Kerberos) and set the share level role for each group. Keep NTFS permissions as the fine grained layer.
4. First copy: use a tool that keeps timestamps and ACLs (Azure Storage Mover, azcopy with the preserve options, or robocopy with `/COPY:DATSOU` over SMB). Run it while users are still on the old server, in waves by share. Measure the real rate and update the plan.
5. Delta copies until the last one fits the window. At the cutover: set the old share read only, run the last delta, point users at the new share (DFS namespace target or the new UNC), and keep the old server read only for the rollback window.
6. Verify: file counts and size per folder on both sides, a sample of ACLs (`icacls`), a user test from each site, and `queries/azure-files-errors.kql` and `queries/azure-files-top-callers.kql` on the first days.
7. If a share needs a fast local cache in a branch office, add Azure File Sync as a separate step. It is not covered here.

Rollback: before the final delta, delete the new share contents and keep the old server. After the cutover, set the old share back to read write and point the namespace back, then copy changes made on the new share back with the same tool.
