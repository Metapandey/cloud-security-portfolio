<#
.SYNOPSIS
  Copy missing required tags from the resource group onto the resources inside it.
.DESCRIPTION
  Only fills tags that are empty on the resource. It never overwrites a value that is already set.
  Run with -WhatIf first. Needs the Az.Resources module and Tag Contributor on the scope.
  Not run in the build environment (no PowerShell or Azure access), so test it on a lab group first.
.EXAMPLE
  ./Set-TagsFromResourceGroup.ps1 -SubscriptionId 00000000-0000-0000-0000-000000000000 -WhatIf
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
  [Parameter(Mandatory = $true)][string]$SubscriptionId,
  [string[]]$Tags = @('customer', 'environment', 'owner', 'cost_centre', 'application'),
  [string]$ResourceGroupName
)

Set-AzContext -SubscriptionId $SubscriptionId | Out-Null

$groups = if ($ResourceGroupName) { Get-AzResourceGroup -Name $ResourceGroupName } else { Get-AzResourceGroup }
$changed = 0

foreach ($rg in $groups) {
  if (-not $rg.Tags) { continue }
  foreach ($res in Get-AzResource -ResourceGroupName $rg.ResourceGroupName) {
    $toAdd = @{}
    foreach ($t in $Tags) {
      $has = $res.Tags -and $res.Tags.ContainsKey($t) -and $res.Tags[$t]
      if (-not $has -and $rg.Tags.ContainsKey($t) -and $rg.Tags[$t]) { $toAdd[$t] = $rg.Tags[$t] }
    }
    if ($toAdd.Count -eq 0) { continue }
    if ($PSCmdlet.ShouldProcess($res.ResourceId, "Add tags: $($toAdd.Keys -join ', ')")) {
      Update-AzTag -ResourceId $res.ResourceId -Tag $toAdd -Operation Merge | Out-Null
      $changed++
    }
  }
}

Write-Output "Resources updated: $changed"
