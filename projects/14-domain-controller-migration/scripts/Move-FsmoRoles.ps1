<#
.SYNOPSIS
  Transfer (never seize) the five FSMO roles to the DCs named in config/target.json.
.DESCRIPTION
  Asks every DC for its replication failures first. Stops if any DC reports one, and also if any DC
  cannot be asked: no answer is not the same as no failures.
  Use -WhatIf to see the plan. Seizing a role is a separate, last resort step in runbooks/05-rollback.md.
  Not compiled or run in the environment that built this repository: test it in a lab first.
#>
[CmdletBinding(SupportsShouldProcess = $true, ConfirmImpact = 'High')]
param(
  [string]$TargetFile = (Join-Path $PSScriptRoot "..\config\target.json")
)
$ErrorActionPreference = 'Stop'
Import-Module ActiveDirectory
$target = Get-Content -Raw -Path $TargetFile | ConvertFrom-Json

$roleMap = [ordered]@{
  'Schema master'         = 'SchemaMaster'
  'Domain naming master'  = 'DomainNamingMaster'
  'Infrastructure master' = 'InfrastructureMaster'
  'RID master'            = 'RIDMaster'
  'PDC emulator'          = 'PDCEmulator'
}

foreach ($role in $roleMap.Keys) {
  if (-not $target.fsmo_targets.$role) { throw "No target DC for $role in $TargetFile" }
}

$bad = @()
$noAnswer = @()
foreach ($dc in Get-ADDomainController -Filter *) {
  try { $bad += @(Get-ADReplicationFailure -Target $dc.HostName -ErrorAction Stop) }
  catch { $noAnswer += "$($dc.HostName): $($_.Exception.Message)" }
}
if ($noAnswer) {
  $noAnswer | ForEach-Object { Write-Warning $_ }
  throw "$($noAnswer.Count) DC(s) could not be checked for replication failures. Fix or remove them before moving any role."
}
if ($bad) {
  $bad | Format-Table Server, Partner, FailureCount, LastError -AutoSize
  throw "Replication failures found. Fix them before moving any role."
}

foreach ($role in $roleMap.Keys) {
  $dest = $target.fsmo_targets.$role
  if ($PSCmdlet.ShouldProcess($dest, "Transfer $role")) {
    Move-ADDirectoryServerOperationMasterRole -Identity $dest -OperationMasterRole $roleMap[$role]
  }
}
Get-ADDomain | Select-Object PDCEmulator, RIDMaster, InfrastructureMaster
Get-ADForest | Select-Object SchemaMaster, DomainNamingMaster
