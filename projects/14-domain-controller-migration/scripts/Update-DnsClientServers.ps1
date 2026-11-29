<#
.SYNOPSIS
  Replace old DC addresses with new ones in the DNS client settings of this machine.
.DESCRIPTION
  Run it on member servers with a management tool or remote execution before the DNS role is removed
  from an old DC. Static settings only. DHCP clients are fixed with scope option 006 (see runbooks/03-cutover.md).
  Not compiled or run in the environment that built this repository: test it in a lab first.
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
  [Parameter(Mandatory)][string[]]$OldAddress,
  [Parameter(Mandatory)][string[]]$NewAddress
)
foreach ($nic in Get-DnsClientServerAddress -AddressFamily IPv4 | Where-Object { $_.ServerAddresses }) {
  $current = @($nic.ServerAddresses)
  if (-not ($current | Where-Object { $OldAddress -contains $_ })) { continue }
  $kept = $current | Where-Object { $OldAddress -notcontains $_ }
  $updated = @($NewAddress) + @($kept) | Select-Object -Unique
  if ($PSCmdlet.ShouldProcess($nic.InterfaceAlias, "DNS servers $($current -join ',') -> $($updated -join ',')")) {
    Set-DnsClientServerAddress -InterfaceIndex $nic.InterfaceIndex -ServerAddresses $updated
  }
}
