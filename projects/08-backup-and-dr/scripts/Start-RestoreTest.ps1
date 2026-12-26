<#
.SYNOPSIS
  Start a test restore of the latest recovery point of one VM's disks into a scratch storage account.
.DESCRIPTION
  Restores disks only, never over the source VM. The operator then builds a VM from the disks in an
  isolated network and runs the checks in runbooks/restore-test.md. Delete the scratch resources after.
  Requires Az.RecoveryServices. Not run in the environment that wrote it.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $VaultResourceGroup,
    [Parameter(Mandatory)] [string] $VaultName,
    [Parameter(Mandatory)] [string] $VmName,
    [Parameter(Mandatory)] [string] $VmResourceGroup,
    [Parameter(Mandatory)] [string] $ScratchStorageAccount,
    [Parameter(Mandatory)] [string] $ScratchResourceGroup
)

$ErrorActionPreference = 'Stop'
$vault = Get-AzRecoveryServicesVault -ResourceGroupName $VaultResourceGroup -Name $VaultName
$container = Get-AzRecoveryServicesBackupContainer -VaultId $vault.ID -ContainerType AzureVM `
    -FriendlyName $VmName -ResourceGroupName $VmResourceGroup
if (@($container).Count -ne 1 -or -not $container) { throw "Expected one backup container for $VmName in $VmResourceGroup, found $(@($container | Where-Object { $_ }).Count)." }
$item = Get-AzRecoveryServicesBackupItem -VaultId $vault.ID -Container $container -WorkloadType AzureVM
$point = Get-AzRecoveryServicesBackupRecoveryPoint -VaultId $vault.ID -Item $item `
    -StartDate (Get-Date).AddDays(-7).ToUniversalTime() -EndDate (Get-Date).ToUniversalTime() |
    Sort-Object RecoveryPointTime -Descending | Select-Object -First 1

if (-not $point) { throw "No recovery point in the last 7 days for $VmName. That is itself a finding." }
Write-Output "Restoring point $($point.RecoveryPointTime) of $VmName"

$job = Restore-AzRecoveryServicesBackupItem -VaultId $vault.ID -RecoveryPoint $point `
    -StorageAccountName $ScratchStorageAccount -StorageAccountResourceGroupName $ScratchResourceGroup
$job = Wait-AzRecoveryServicesBackupJob -VaultId $vault.ID -Job $job
Write-Output ("Job status: {0}, started {1}, ended {2}, duration {3}" -f `
    $job.Status, $job.StartTime, $job.EndTime, ($job.EndTime - $job.StartTime))
Write-Output "Record the duration in templates/restore-test-record.md. It feeds the real RTO."
