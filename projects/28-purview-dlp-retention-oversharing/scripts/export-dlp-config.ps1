<#
.SYNOPSIS
  Read-only collector. Writes the DLP, retention and sharing configuration of a tenant to one JSON file in
  the shape that check_dlp.py reads.

.DESCRIPTION
  Nothing is changed. The script reads DLP policies and rules, retention policies and labels, eDiscovery
  cases and two role groups from Security and Compliance PowerShell, and the sharing settings from SharePoint
  Online and Exchange Online. Connect first, then run it:

    Connect-IPPSSession
    Connect-ExchangeOnline -Prefix ExOnline
    Connect-SPOService -Url https://contoso-admin.sharepoint.com

  Keep the ExOnline prefix. Both Exchange Online and Security and Compliance PowerShell have a
  Get-AdminAuditLogConfig cmdlet, and the second one always reports the audit log as off.

  A setting that cannot be read is left out of the file, and the checker then reports NOT CHECKED, which
  is better than a wrong PASS. Three things cannot be read by any cmdlet:
    - when a policy went into its current mode. The script uses the last change date of the policy
      (WhenChangedUTC) as a stand-in, so a policy edited later looks newer than it is.
    - whether DLP alerts reach a workspace. Pass -DlpAlertsToWorkspace only after you have confirmed the
      connector in Microsoft Sentinel. Without the switch the key is left out.
    - the help link in a policy tip. Pass -HelpUrl, the page your policy tips point to, only after you have
      checked that every policy tip links to it. Without it the key is left out and OPS-03 is NOT CHECKED.
  Purview does not store case reviews. Pass -CaseReviewFile, a CSV with the columns name and lastReviewed,
  to set them. Without it every case shows no review, and DSC-01 may fail for old cases.

  This script was written from the cmdlet documentation and has not been run. The shape of
  ContentContainsSensitiveInformation, the way a sensitivity label condition is held on a rule, the
  location properties and the property names of Get-SPOTenant are the parts most likely to need a fix in your
  tenant. Run it in a lab tenant first and compare the file with data/dlp-export.sample.json. The output holds
  real policy, group and site names. Keep it out of any repository.

.EXAMPLE
  ./export-dlp-config.ps1 -TenantName contoso -OutFile dlp-export.json
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$TenantName,
    [string]$OutFile = 'dlp-export.json',
    [string]$CaseReviewFile,
    [string]$HelpUrl,
    [switch]$DlpAlertsToWorkspace
)

$ErrorActionPreference = 'Stop'

if (-not (Get-Command Get-DlpCompliancePolicy -ErrorAction SilentlyContinue)) {
    throw 'Get-DlpCompliancePolicy is not available. Run Connect-IPPSSession first.'
}

function Test-Location {
    param($Policy, [string]$Property)
    return @($Policy.$Property).Count -gt 0
}

function Join-Ordered {
    param($First, $Second)
    $out = [ordered]@{}
    foreach ($k in $First.Keys) { $out[$k] = $First[$k] }
    foreach ($k in $Second.Keys) { $out[$k] = $Second[$k] }
    return [pscustomobject]$out
}

function ConvertTo-RuleAction {
    param($Rule)
    if ($Rule.BlockAccess -eq $true) {
        if ("$($Rule.NotifyAllowOverride)" -match 'WithJustification|WithoutJustification|FalsePositive') { return 'block_override' }
        return 'block'
    }
    if (@($Rule.NotifyUser).Count -gt 0) { return 'tip' }
    return 'audit'
}

# ---------------------------------------------------------------- DLP policies and rules
$dlp = foreach ($p in @(Get-DlpCompliancePolicy)) {
    $locations = @()
    if (Test-Location $p 'ExchangeLocation')   { $locations += 'Exchange' }
    if (Test-Location $p 'SharePointLocation') { $locations += 'SharePoint' }
    if (Test-Location $p 'OneDriveLocation')   { $locations += 'OneDrive' }
    if (Test-Location $p 'TeamsLocation')      { $locations += 'Teams' }
    $allUsers = (@($p.ExchangeLocation).Name -contains 'All') -or (@($p.TeamsLocation).Name -contains 'All')
    $rules = foreach ($r in @(Get-DlpComplianceRule -Policy $p.Name)) {
        $audience = 'any'
        if ($r.AccessScope -eq 'NotInOrganization') { $audience = 'external' }
        elseif ($r.AccessScope -eq 'InOrganization') { $audience = 'internal' }
        $base = [ordered]@{
            name                          = $r.Name
            audience                      = $audience
            action                        = ConvertTo-RuleAction $r
            notifyUser                    = (@($r.NotifyUser).Count -gt 0)
            overrideRequiresJustification = ("$($r.NotifyAllowOverride)" -match 'WithJustification')
            alert                         = (@($r.GenerateAlert).Count -gt 0)
            severity                      = "$($r.ReportSeverityLevel)"
        }
        $sensitive = @($r.ContentContainsSensitiveInformation)
        if ($sensitive.Count -eq 0) {
            Join-Ordered $base ([ordered]@{ label = $null })
            continue
        }
        foreach ($s in $sensitive) {
            Join-Ordered $base ([ordered]@{
                sit           = $s.name
                minCount      = [int]$s.mincount
                maxCount      = if ($s.maxcount -and [int]$s.maxcount -gt 0) { [int]$s.maxcount } else { $null }
                minConfidence = [int]$s.minconfidence
            })
        }
    }
    $item = [ordered]@{
        name      = $p.Name
        mode      = "$($p.Mode)"
        modeSince = ([datetime]$p.WhenChangedUTC).ToString('yyyy-MM-dd')
        locations = $locations
        scope     = if ($allUsers) { @{ type = 'All' } } else { @{ type = 'Group'; groups = @($p.ExchangeLocation).Name } }
        rules     = @($rules)
    }
    if ($HelpUrl) { $item.helpUrl = $HelpUrl }
    $item
}

# ---------------------------------------------------------------- retention policies and labels
$published = @{}
$retPolicies = foreach ($p in @(Get-RetentionCompliancePolicy)) {
    $rule = Get-RetentionComplianceRule -Policy $p.Name | Select-Object -First 1
    foreach ($tag in @($rule.PublishComplianceTag)) { if ($tag) { $published["$tag"] = $true } }
    if (-not $rule.RetentionDuration) { continue }   # a policy that only publishes labels
    $locations = @()
    if (Test-Location $p 'ExchangeLocation')     { $locations += 'Exchange' }
    if (Test-Location $p 'SharePointLocation')   { $locations += 'SharePoint' }
    if (Test-Location $p 'OneDriveLocation')     { $locations += 'OneDrive' }
    if (Test-Location $p 'TeamsChatLocation')    { $locations += 'TeamsChat' }
    if (Test-Location $p 'TeamsChannelLocation') { $locations += 'TeamsChannel' }
    [ordered]@{
        name         = $p.Name
        locations    = $locations
        durationDays = [int]$rule.RetentionDuration
        action       = "$($rule.RetentionComplianceAction)"
    }
}
$retLabels = foreach ($t in @(Get-ComplianceTag)) {
    [ordered]@{
        name              = $t.Name
        durationDays      = if ($t.RetentionDuration -is [ValueType]) { [int]$t.RetentionDuration } else { 0 }
        action            = "$($t.RetentionAction)"
        record            = [bool]$t.IsRecordLabel
        dispositionReview = (@($t.ReviewerEmail).Count -gt 0)
        published         = [bool]$published["$($t.Name)"]
    }
}

# ---------------------------------------------------------------- eDiscovery cases and role groups
$reviews = @{}
if ($CaseReviewFile) { foreach ($row in Import-Csv $CaseReviewFile) { $reviews[$row.name] = $row.lastReviewed } }
$cases = foreach ($c in @(Get-ComplianceCase)) {
    [ordered]@{
        name         = $c.Name
        status       = if ("$($c.Status)" -eq 'Active') { 'Active' } else { "$($c.Status)" }
        createdOn    = ([datetime]$c.CreatedDateTime).ToString('yyyy-MM-dd')
        lastReviewed = $reviews[$c.Name]
    }
}
$roleGroups = foreach ($name in 'Content Explorer Content Viewer', 'eDiscovery Manager') {
    try { [ordered]@{ name = $name; members = @(Get-RoleGroupMember -Identity $name).Count } } catch { Write-Warning "Cannot read role group $name" }
}

# ---------------------------------------------------------------- tenant settings
$settings = [ordered]@{}
try {
    $spo = Get-SPOTenant
    $settings.sharePointSharingCapability          = "$($spo.SharingCapability)"
    $settings.anyoneLinkExpireDays                 = [int]$spo.RequireAnonymousLinksExpireInDays
    $settings.defaultSharingLinkType               = "$($spo.DefaultSharingLinkType)"
    $settings.showEveryoneExceptExternalUsersClaim = [bool]$spo.ShowEveryoneExceptExternalUsersClaim
    $settings.externalUserExpirationRequired       = [bool]$spo.ExternalUserExpirationRequired
    $settings.externalUserExpireInDays             = [int]$spo.ExternalUserExpireInDays
    $settings.sharingDomainRestrictionMode         = "$($spo.SharingDomainRestrictionMode)"
} catch { Write-Warning "Cannot read SharePoint tenant settings: $($_.Exception.Message)" }
try {
    $settings.auditLogIngestion = [bool](Get-ExOnlineAdminAuditLogConfig).UnifiedAuditLogIngestionEnabled
} catch { Write-Warning 'Cannot read the audit log setting. Is Connect-ExchangeOnline -Prefix ExOnline done?' }
if ($DlpAlertsToWorkspace) { $settings.dlpAlertsToWorkspace = $true }

$export = [ordered]@{
    tenant           = [ordered]@{ name = $TenantName; id = (Get-OrganizationConfig -ErrorAction SilentlyContinue).Guid; collected = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ') }
    tenantSettings   = $settings
    dlpPolicies      = @($dlp)
    retentionPolicies = @($retPolicies)
    retentionLabels  = @($retLabels)
    cases            = @($cases)
    roleGroups       = @($roleGroups)
}
$export | ConvertTo-Json -Depth 8 | Set-Content -Path $OutFile -Encoding utf8
Write-Host "Wrote $OutFile. It holds real names. Keep it out of any repository."
