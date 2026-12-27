<#
.SYNOPSIS
    Turn Restricted Content Discovery on, or off again, for the sites in wave W0 of the cleanup plan.

.DESCRIPTION
    Reads the plan written by cleanup_plan.py --csv and picks the rows with wave W0 and action RCD.
    It shows what it would do and changes nothing unless you add -Apply. Each change is written to a log file.

    What Restricted Content Discovery does and does not do: it keeps a SharePoint site out of organisation-wide
    search and Copilot answers while the owners fix the permissions. It does not change who can open the files,
    it does not work on OneDrive, and a person who owns a file or opened it recently can still get it in an
    answer. It is meant as a temporary control. Use -Remove when a site has been fixed and checked.

    Not run: this was not parsed or run with PowerShell in the build environment. The Set-SPOSite parameter is the
    one Microsoft documents for this feature. Test on a lab site first, and allow time for the change to spread
    through search, which can take longer on large sites.

.PARAMETER PlanCsv
    The plan file from cleanup_plan.py --csv.

.PARAMETER Apply
    Make the change. Without it the script only prints.

.PARAMETER Remove
    Turn the setting off instead of on, for the sites in the plan.

.EXAMPLE
    ./apply-interim-controls.ps1 -PlanCsv plan.csv
    ./apply-interim-controls.ps1 -PlanCsv plan.csv -Apply
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)][string]$PlanCsv,
    [switch]$Apply,
    [switch]$Remove,
    [string]$LogFile = 'interim-controls.log'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$value = -not $Remove
$targets = @(Import-Csv -Path $PlanCsv | Where-Object { $_.wave -eq 'W0' -and $_.actions -eq 'RCD' })
if ($targets.Count -eq 0) { Write-Host 'No W0 sites with the RCD action in the plan.'; return }

foreach ($t in $targets) {
    $line = '{0}  RestrictContentOrgWideSearch -> {1}  {2}' -f (Get-Date -Format 's'), $value, $t.site_url
    if (-not $Apply) {
        Write-Host ('PREVIEW  ' + $line)
        continue
    }
    if ($PSCmdlet.ShouldProcess($t.site_url, "Set RestrictContentOrgWideSearch to $value")) {
        Set-SPOSite -Identity $t.site_url -RestrictContentOrgWideSearch $value
        Add-Content -Path $LogFile -Value $line
        Write-Host ('DONE     ' + $line)
    }
}
if (-not $Apply) { Write-Host 'Nothing was changed. Add -Apply to make these changes.' }
