<#
.SYNOPSIS
    Read-only collector for the Copilot oversharing assessment. Changes nothing in the tenant.

.DESCRIPTION
    Writes site-list.csv with what Get-SPOSite can tell you for every SharePoint site and OneDrive:
    address, title, owner, template, last change, label id and whether Restricted Content Discovery is on.
    It leaves the counts empty, because Get-SPOSite does not hold them. Fill those from:
      - the data access governance reports (site permissions, Everyone except external users, sharing links,
        labelled files) in the SharePoint admin center, which need SharePoint Advanced Management
      - query Q-01 for how often Copilot cited each site
    With -StartReports the script also asks SharePoint to build two of those reports. Starting a report writes
    nothing to any site, but it is a request to the tenant, so it is off unless you ask for it.

    Not run: this was not parsed or run with PowerShell in the build environment. Check the cmdlet and
    property names in a lab with Get-Help before you rely on them.

.PARAMETER AdminUrl
    The SharePoint admin address, for example https://contoso-admin.sharepoint.example (placeholder).

.PARAMETER OutFile
    Where to write the site list. It holds real site addresses, so keep it out of any repository.

.PARAMETER StartReports
    Also start the site permissions report (sites with more than 100 people) and the Everyone except external users report.

.EXAMPLE
    ./collect-oversharing-data.ps1 -AdminUrl https://contoso-admin.sharepoint.example -OutFile site-list.csv
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$AdminUrl,
    [string]$OutFile = 'site-list.csv',
    [switch]$StartReports
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if (-not (Get-Command Get-SPOSite -ErrorAction SilentlyContinue)) {
    throw 'Install the Microsoft.Online.SharePoint.PowerShell module and run Connect-SPOService first.'
}
Connect-SPOService -Url $AdminUrl

$now = Get-Date
$rows = foreach ($site in Get-SPOSite -Limit All -IncludePersonalSite $true) {
    $workload = if ($site.Url -like '*-my.*/personal/*') { 'OneDrive' } elseif ($site.Template -like 'GROUP*') { 'Teams' } else { 'SharePoint' }
    $age = if ($site.LastContentModifiedDate) { [int]($now - $site.LastContentModifiedDate).TotalDays } else { '' }
    [pscustomobject][ordered]@{
        site_url                 = $site.Url
        site_name                = $site.Title
        workload                 = $workload
        owner                    = $site.Owner
        items                    = ''
        sensitive_items          = ''
        label                    = $site.SensitivityLabel
        everyone_except_external = ''
        org_wide_links           = ''
        anyone_links             = ''
        guests                   = ''
        members                  = ''
        last_activity_days       = $age
        rcd                      = if ($site.RestrictContentOrgWideSearch) { 1 } else { 0 }
        copilot_cited_30d        = ''
    }
}
$rows | Export-Csv -Path $OutFile -NoTypeInformation -Encoding UTF8
Write-Host ('Wrote {0} sites to {1}. Fill the empty columns before you run assess_exposure.py.' -f @($rows).Count, $OutFile)

if ($StartReports) {
    # Names as documented for the SharePoint Online module. Run Get-Help Start-SPODataAccessGovernanceInsight -Full to confirm.
    Start-SPODataAccessGovernanceInsight -ReportEntity PermissionedUsers -Workload SharePoint -ReportType Snapshot -Name 'OversharingBaseline' -CountOfUsersMoreThan 100
    Start-SPODataAccessGovernanceInsight -ReportEntity EveryoneExceptExternalUsers -ReportType Snapshot
    Write-Host 'Reports started. Track them with Get-SPODataAccessGovernanceInsight and download them from the admin center.'
}
