<#
.SYNOPSIS
  Report Site Recovery replication health for every protected item in a vault.
.DESCRIPTION
  Read-only. Needs the Az.Accounts and Az.RecoveryServices modules and Reader on the vault.
  Not run against a live vault when this file was written.
.EXAMPLE
  ./Get-ReplicationReport.ps1 -VaultResourceGroup rg-contoso-dr -VaultName rsv-contoso-dr
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$VaultResourceGroup,
    [Parameter(Mandatory)][string]$VaultName,
    [int]$RpoTargetMinutes = 15
)

$ErrorActionPreference = 'Stop'
$vault = Get-AzRecoveryServicesVault -ResourceGroupName $VaultResourceGroup -Name $VaultName
Set-AzRecoveryServicesAsrVaultContext -Vault $vault | Out-Null

$rows = foreach ($fabric in Get-AzRecoveryServicesAsrFabric) {
    foreach ($container in Get-AzRecoveryServicesAsrProtectionContainer -Fabric $fabric) {
        foreach ($item in Get-AzRecoveryServicesAsrReplicationProtectedItem -ProtectionContainer $container) {
            [pscustomobject]@{
                Machine          = $item.FriendlyName
                ReplicationState = $item.ProtectionState
                Health           = $item.ReplicationHealth
                LastTestFailover = $item.LastSuccessfulTestFailoverTime
                FailoverReady    = $item.AllowedOperations -contains 'TestFailover'
            }
        }
    }
}

$rows | Sort-Object Health, Machine | Format-Table -AutoSize
$bad = @($rows | Where-Object { $_.Health -ne 'Normal' })
if ($bad.Count -gt 0) {
    Write-Warning "$($bad.Count) machine(s) are not in a normal replication state."
    exit 1
}
