<#
.SYNOPSIS
  Read the tenant settings that the standard checks and write them as one JSON file. It changes nothing.

.DESCRIPTION
  Values a cmdlet cannot answer (the agreement, open sites, training, the last log review and so on) are
  parameters. Leave one out and the checker reports NOT CHECKED, which is better than a guess.
  The rules CR-2 to CR-4 are found by name, so name them "CR-2 ...", "CR-3 ..." and "CR-4 ..." in the portal.

  Connect first: Connect-IPPSSession, Connect-ExchangeOnline -Prefix ExOnline, Connect-SPOService and
  Connect-MgGraph -Scopes Policy.Read.All. Written from the cmdlet documentation and not run.
  The export holds real policy names. Keep it out of any repository.

.EXAMPLE
  ./export-copilot-config.ps1 -TenantName contoso -PhiGroupWebSearch Disabled -OutFile copilot-export.json
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$TenantName,
    [string]$Standard = (Join-Path $PSScriptRoot '../config/copilot-hipaa-standard.json'),
    [string]$OutFile = 'copilot-export.json',
    [string]$DeviceRuleName = 'Contoso-CA-Copilot-Compliant-Device',
    [string]$MfaRuleName,
    [string]$BreakGlassGroupId,
    [Nullable[bool]]$BaaConfirmed,
    [Nullable[int]]$RiskAnalysisAgeDays,
    [Nullable[int]]$OpenPhiSites,
    [Nullable[bool]]$LicensedByGroup,
    [Nullable[bool]]$PhiSitesDefaultLabelled,
    [ValidateSet('Disabled', 'Enabled', 'NotConfigured')][string]$PhiGroupWebSearch,
    [Nullable[bool]]$CopilotToWorkspace,
    [Nullable[int]]$TrainedPercent,
    [Nullable[int]]$DaysSinceLogReview
)

$ErrorActionPreference = 'Stop'
$std = Get-Content -Raw -Path $Standard | ConvertFrom-Json

# Add a value only when it is known.
function Add-Known {
    param([System.Collections.IDictionary]$Target, [string]$Key, $Value)
    if ($null -ne $Value -and "$Value" -ne '') { $Target[$Key] = $Value }
}

$agreements = [ordered]@{}; $access = [ordered]@{}; $people = [ordered]@{}; $web = [ordered]@{}
Add-Known $agreements 'baaConfirmed' $BaaConfirmed
Add-Known $agreements 'riskAnalysisAgeDays' $RiskAnalysisAgeDays
Add-Known $access 'openPhiSites' $OpenPhiSites
Add-Known $access 'licensedByGroup' $LicensedByGroup
Add-Known $people 'trainedPercent' $TrainedPercent
Add-Known $people 'daysSinceLogReview' $DaysSinceLogReview
Add-Known $web 'phiUsers' $PhiGroupWebSearch

$wanted = $std.sensitiveInfoTypes.name
$types = @(Get-DlpSensitiveInformationType | Where-Object { $wanted -contains $_.Name } | ForEach-Object { $_.Name })

# staffRights stays out of the export when it cannot be read, so LBL-04 is NOT CHECKED and never a false pass.
$label = [ordered]@{ exists = $false; encryption = $false }
$found = Get-Label -Identity $std.label.name -ErrorAction SilentlyContinue
if ($found) {
    $label.exists = $true
    # The label keeps its settings as JSON text in LabelActions.
    $encrypt = @($found.LabelActions | ForEach-Object { $_ | ConvertFrom-Json } | Where-Object { $_.Type -eq 'encrypt' })
    $label.encryption = $encrypt.Count -gt 0
    $rights = ($encrypt.Settings | Where-Object { $_.Key -eq 'rightsdefinitions' }).Value
    if ($rights) { $label.staffRights = @(($rights | ConvertFrom-Json) | ForEach-Object { $_.Rights -split ',' } | Sort-Object -Unique) }
}
$auto = @(Get-AutoSensitivityLabelPolicy | Where-Object { $_.ApplySensitivityLabel -eq $std.label.name -or $_.ApplySensitivityLabel -eq $found.Guid })
$label.autoLabelMode = if ($auto) { "$($auto[0].Mode)" } else { 'Missing' }
$label.sharePointLabelsEnabled = [bool](Get-SPOTenant).EnableAIPIntegration
Add-Known $label 'phiSitesDefaultLabelled' $PhiSitesDefaultLabelled

$copilotDlp = [ordered]@{}
$rules = @(Get-DlpComplianceRule)
foreach ($r in $std.copilotRules) {
    $match = $rules | Where-Object { $_.Name -like "$($r.id) *" -or $_.Name -eq $r.name } | Select-Object -First 1
    if (-not $match) { $copilotDlp[$r.id] = [ordered]@{ mode = 'Missing'; scope = 'None'; confidence = 0 }; continue }
    $policy = Get-DlpCompliancePolicy -Identity $match.ParentPolicyName
    $all = "$($policy.Locations | ConvertTo-Json -Depth 10 -Compress)" -match 'Tenant'
    $level = [regex]::Match("$($match.AdvancedRule)", 'minconfidence\D+(\d+)', 'IgnoreCase').Groups[1].Value
    $copilotDlp[$r.id] = [ordered]@{ mode = "$($policy.Mode)"; scope = $(if ($all) { 'All' } else { 'Group' }); confidence = [int]("0$level") }
}

$ca = [ordered]@{}
$device = Get-MgIdentityConditionalAccessPolicy -Filter "displayName eq '$DeviceRuleName'"
$ca.copilotDeviceState = if ($device) { "$($device.State)" } else { 'missing' }
$ca.copilotDeviceGrant = @($device.GrantControls.BuiltInControls)
if ($BreakGlassGroupId) { $ca.breakGlassExcluded = @($device.Conditions.Users.ExcludeGroups) -contains $BreakGlassGroupId }
if ($MfaRuleName) {
    $mfa = Get-MgIdentityConditionalAccessPolicy -Filter "displayName eq '$MfaRuleName'"
    $ca.mfaState = if ($mfa) { "$($mfa.State)" } else { 'missing' }
}

$days = @{ SevenDays = 7; OneMonth = 30; ThreeMonths = 90; SixMonths = 180; NineMonths = 270; TwelveMonths = 365; ThreeYears = 1095; FiveYears = 1825; SevenYears = 2555; TenYears = 3650 }
$audit = [ordered]@{ unifiedAuditLog = [bool](Get-ExOnlineAdminAuditLogConfig).UnifiedAuditLogIngestionEnabled }
$auditPolicy = Get-UnifiedAuditLogRetentionPolicy | Where-Object { $_.RecordTypes -contains 'CopilotInteraction' } | Sort-Object Priority | Select-Object -First 1
if ($auditPolicy) { $audit.copilotRecordRetentionDays = $days["$($auditPolicy.RetentionDuration)"] }
Add-Known $audit 'copilotToWorkspace' $CopilotToWorkspace

$retention = [ordered]@{ copilotLocationPolicy = $false; copilotInteractionDays = 0 }
$appPolicy = Get-AppRetentionCompliancePolicy | Where-Object { "$($_.Applications)" -match 'M365Copilot' } | Select-Object -First 1
if ($appPolicy) {
    $retention.copilotLocationPolicy = $true
    $retention.copilotInteractionDays = [int](Get-AppRetentionComplianceRule -Policy $appPolicy.Name | Select-Object -First 1).RetentionDuration
}

[ordered]@{
    tenant            = [ordered]@{ name = $TenantName; collected = (Get-Date).ToUniversalTime().ToString('s') + 'Z' }
    agreements        = $agreements
    infoTypes         = [ordered]@{ created = $types }
    label             = $label
    copilotDlp        = $copilotDlp
    webSearch         = $web
    conditionalAccess = $ca
    access            = $access
    audit             = $audit
    retention         = $retention
    people            = $people
} | ConvertTo-Json -Depth 10 | Set-Content -Path $OutFile -Encoding utf8
Write-Host "Wrote $OutFile. Nothing in the tenant was changed."
