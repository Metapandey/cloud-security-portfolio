<#
.SYNOPSIS
  Protect Azure VMs with the vault policy that matches their 'backup-tier' tag.
.DESCRIPTION
  Reads the tag backup-tier (gold, silver or bronze) and enables backup with the policy
  named vm-<tier>. VMs without the tag are listed and left alone. Use -WhatIf first.
  Requires the Az.Compute and Az.RecoveryServices modules. Not run in the environment that wrote it.
.EXAMPLE
  ./Enable-VmBackupByTag.ps1 -VaultResourceGroup rg-backup -VaultName rsv-contoso-backup -WhatIf
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)] [string] $VaultResourceGroup,
    [Parameter(Mandatory)] [string] $VaultName,
    [string] $TagName = 'backup-tier'
)

$ErrorActionPreference = 'Stop'
$vault = Get-AzRecoveryServicesVault -ResourceGroupName $VaultResourceGroup -Name $VaultName
$untagged = @()

foreach ($vm in Get-AzVM) {
    $tier = $vm.Tags[$TagName]
    if (-not $tier) { $untagged += $vm.Name; continue }

    $policy = Get-AzRecoveryServicesBackupProtectionPolicy -VaultId $vault.ID -Name "vm-$tier" -ErrorAction SilentlyContinue
    if (-not $policy) {
        Write-Warning "$($vm.Name): no policy named vm-$tier in the vault, skipped"
        continue
    }
    if ($PSCmdlet.ShouldProcess($vm.Name, "Enable backup with policy vm-$tier")) {
        Enable-AzRecoveryServicesBackupProtection -VaultId $vault.ID -Policy $policy `
            -Name $vm.Name -ResourceGroupName $vm.ResourceGroupName | Out-Null
        Write-Output "$($vm.Name): protected with vm-$tier"
    }
}

if ($untagged.Count -gt 0) {
    Write-Warning "VMs with no '$TagName' tag, not protected: $($untagged -join ', ')"
}
