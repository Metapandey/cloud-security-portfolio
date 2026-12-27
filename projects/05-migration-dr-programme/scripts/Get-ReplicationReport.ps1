<#
.SYNOPSIS
  Report Site Recovery replication health and RPO for every protected item in a vault.
.DESCRIPTION
  Read-only. Needs the Az.Accounts and Az.RecoveryServices modules and Reader on the vault.
  Exits 1 when a machine is unhealthy, over -RpoTargetMinutes, or reports no RPO, and when nothing is protected.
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
            # Azure to Azure items carry RpoInSeconds, VMware items on the newer appliance carry LastRpoInSeconds.
            $seconds = $item.ProviderSpecificDetails.RpoInSeconds
            if ($null -eq $seconds) { $seconds = $item.ProviderSpecificDetails.LastRpoInSeconds }
            $rpo = $null
            if ($null -ne $seconds) { $rpo = [math]::Round($seconds / 60, 1) }
            [pscustomobject]@{
                Machine          = $item.FriendlyName
                ReplicationState = $item.ProtectionState
                Health           = $item.ReplicationHealth
                RpoMinutes       = $rpo
                RpoMet           = ($null -ne $rpo) -and ($rpo -le $RpoTargetMinutes)
                LastTestFailover = $item.LastSuccessfulTestFailoverTime
                FailoverReady    = $item.AllowedOperations -contains 'TestFailover'
            }
        }
    }
}

$rows | Sort-Object Health, Machine | Format-Table -AutoSize
if (-not $rows) {
    Write-Warning "No protected machines found in $VaultName."
    exit 1
}
$bad = @($rows | Where-Object { $_.Health -ne 'Normal' })
$late = @($rows | Where-Object { -not $_.RpoMet })
if ($bad.Count -gt 0) { Write-Warning "$($bad.Count) machine(s) are not in a normal replication state." }
if ($late.Count -gt 0) { Write-Warning "$($late.Count) machine(s) are over the RPO target of $RpoTargetMinutes minutes or report no RPO." }
if ($bad.Count -gt 0 -or $late.Count -gt 0) { exit 1 }
