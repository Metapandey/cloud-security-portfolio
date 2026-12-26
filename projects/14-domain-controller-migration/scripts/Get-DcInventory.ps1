<#
.SYNOPSIS
  Export domain controller facts to the CSV layout that dc_readiness.py and post_cutover_check.py read.
.DESCRIPTION
  Read only. Needs the ActiveDirectory module (RSAT) and rights to query AD and the DCs.
  A DC that does not answer is still listed. What could not be read is named in the collect_errors column,
  and the Python checks treat that as a blocker, because an empty answer must not look like a healthy DC.
  SYSVOL mode comes from the forest wide DFSR migration state (dfsrmig), so every DC gets the same value.
  Not compiled or run in the environment that built this repository: test it in a lab first.
#>
[CmdletBinding()]
param(
  [string]$OutFile = ".\dc-inventory.csv"
)
Import-Module ActiveDirectory -ErrorAction Stop

$roleNames = @{
  SchemaMaster         = 'Schema master'
  DomainNamingMaster   = 'Domain naming master'
  PDCEmulator          = 'PDC emulator'
  RIDMaster            = 'RID master'
  InfrastructureMaster = 'Infrastructure master'
}

$state = (& dfsrmig.exe /getglobalstate 2>&1 | Out-String)
$sysvol = if ($state -match 'Eliminated') { 'DFSR' } else { 'FRS' }   # Prepared or Redirected still needs finishing

$rows = @(foreach ($dc in Get-ADDomainController -Filter *) {
  $errors = @()
  $services = @()
  try {
    # A service that is not installed is normal, so only the inner call stays quiet.
    $services = @(Invoke-Command -ComputerName $dc.HostName -ErrorAction Stop -ScriptBlock {
      Get-Service -Name DNS, DHCPServer, CertSvc, Spooler, IAS -ErrorAction SilentlyContinue |
        Where-Object Status -eq 'Running' | Select-Object -ExpandProperty Name
    })
  } catch {
    $errors += 'services'
    Write-Warning "$($dc.HostName): services not read. $($_.Exception.Message)"
  }
  $other = @()
  if ($services -contains 'CertSvc') { $other += 'Certificate authority' }
  if ($services -contains 'Spooler') { $other += 'Print server' }
  if ($services -contains 'IAS')     { $other += 'NPS' }

  $partners = @()
  try {
    $partners = @(Get-ADReplicationPartnerMetadata -Target $dc.HostName -ErrorAction Stop)
  } catch {
    $errors += 'replication'
    Write-Warning "$($dc.HostName): replication not read. $($_.Exception.Message)"
  }
  $last = ($partners | Measure-Object -Property LastReplicationSuccess -Minimum).Minimum
  $fails = ($partners | Measure-Object -Property ConsecutiveReplicationFailures -Sum).Sum

  [pscustomobject]@{
    name              = $dc.Name
    site              = $dc.Site
    ip                = $dc.IPv4Address
    os                = $dc.OperatingSystem
    global_catalog    = if ($dc.IsGlobalCatalog) { 'yes' } else { 'no' }
    fsmo_roles        = (($dc.OperationMasterRoles | ForEach-Object { $roleNames[$_.ToString()] }) -join ';')
    sysvol_repl       = $sysvol
    dns_server        = if ($services -contains 'DNS') { 'yes' } else { 'no' }
    dhcp_server       = if ($services -contains 'DHCPServer') { 'yes' } else { 'no' }
    other_roles       = ($other -join ';')
    repl_failures     = [int]$fails
    last_repl_success = if ($last) { $last.ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ') } else { '1970-01-01T00:00:00Z' }
    collect_errors    = ($errors -join ';')
  }
})
$rows | Export-Csv -Path $OutFile -NoTypeInformation -Encoding utf8
Write-Output "Wrote $($rows.Count) domain controllers to $OutFile"
$incomplete = @($rows | Where-Object collect_errors)
if ($incomplete) { Write-Warning "$($incomplete.Count) DC(s) could not be read fully: $($incomplete.name -join ', ')" }
