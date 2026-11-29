<#
.SYNOPSIS
  Transfer (never seize) the five FSMO roles to the DCs named in config/target.json.
.DESCRIPTION
  Runs a replication summary first and stops if any DC reports failures.
  Use -WhatIf to see the plan. Seizing a role is a separate, last resort step in runbooks/05-rollback.md.
  Not compiled or run in the environment that built this repository: test it in a lab first.
#>
[CmdletBinding(SupportsShouldProcess = $true, ConfirmImpact = 'High')]
param(
  [string]$TargetFile = (Join-Path $PSScriptRoot "..\config\target.json")
)
Import-Module ActiveDirectory -ErrorAction Stop
$target = Get-Content -Raw -Path $TargetFile | ConvertFrom-Json

$roleMap = [ordered]@{
  'Schema master'         = 'SchemaMaster'
  'Domain naming master'  = 'DomainNamingMaster'
  'Infrastructure master' = 'InfrastructureMaster'
  'RID master'            = 'RIDMaster'
  'PDC emulator'          = 'PDCEmulator'
}

$bad = Get-ADReplicationFailure -Target (Get-ADDomainController -Filter *).HostName -ErrorAction SilentlyContinue
if ($bad) {
  $bad | Format-Table Server, Partner, FailureCount, LastError -AutoSize
  throw "Replication failures found. Fix them before moving any role."
}

foreach ($role in $roleMap.Keys) {
  $dest = $target.fsmo_targets.$role
  if (-not $dest) { throw "No target DC for $role in $TargetFile" }
  if ($PSCmdlet.ShouldProcess($dest, "Transfer $role")) {
    Move-ADDirectoryServerOperationMasterRole -Identity $dest -OperationMasterRole $roleMap[$role]
  }
}
Get-ADDomain | Select-Object PDCEmulator, RIDMaster, InfrastructureMaster
Get-ADForest | Select-Object SchemaMaster, DomainNamingMaster
