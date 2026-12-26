<#
.SYNOPSIS
  Read-only collector. Writes the sensitivity label configuration of a tenant to one JSON file in the shape
  that check_labels.py reads.

.DESCRIPTION
  Nothing is changed. The script reads labels, label policies and auto-labeling policies from Security and
  Compliance PowerShell, and a few tenant settings from Exchange Online, SharePoint, Microsoft Graph and the
  AIPService module.
  Connect first, then run it:

    Connect-IPPSSession
    Connect-ExchangeOnline -Prefix ExOnline
    Connect-SPOService -Url https://contoso-admin.sharepoint.com
    Connect-MgGraph -Scopes Directory.Read.All
    Connect-AipService

  Keep the ExOnline prefix. Both Exchange Online and Security and Compliance PowerShell have a
  Get-AdminAuditLogConfig cmdlet, and the second one always reports the audit log as off.

  A setting that cannot be read is left out of the file, and the checker then reports NOT CHECKED, which
  is better than a wrong PASS. Label activity export to a workspace cannot be read by any cmdlet, so pass
  -LabelActivityToWorkspace only after you have confirmed that the Microsoft Purview Information Protection
  connector is on in Microsoft Sentinel. Without the switch the key is left out.

  This script was written from the cmdlet documentation and has not been run. The shape of the Settings
  and LabelActions strings, and the Type value of a policy location, are the parts most likely to need a fix
  in your tenant. Run it in a lab tenant first and compare the file with data/labels-export.sample.json.
  The output holds real group names and domains. Keep it out of any repository.

.EXAMPLE
  ./export-label-config.ps1 -TenantName contoso -OutFile labels-export.json
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$TenantName,
    [string]$OutFile = 'labels-export.json',
    [switch]$LabelActivityToWorkspace
)

$ErrorActionPreference = 'Stop'

if (-not (Get-Command Get-Label -ErrorAction SilentlyContinue)) {
    throw 'Get-Label is not available. Run Connect-IPPSSession first.'
}

function Get-LabelAction {
    param($Label, [string]$Type)
    foreach ($raw in @($Label.LabelActions)) {
        try { $action = $raw | ConvertFrom-Json } catch { continue }
        if ($action.Type -eq $Type) { return $action }
    }
    return $null
}

function Get-ActionValue {
    param($Action, [string]$Key)
    if ($null -eq $Action) { return $null }
    $hit = @($Action.Settings) | Where-Object { $_.Key -eq $Key } | Select-Object -First 1
    if ($hit) { return $hit.Value }
    return $null
}

function ConvertTo-Bool {
    param($Value)
    if ($null -eq $Value) { return $null }
    return ([string]$Value).ToLower() -eq 'true'
}

# A policy Settings entry looks like "[mandatory, true]". Return a hashtable keyed by lower case name.
function ConvertFrom-PolicySettings {
    param($Policy)
    $map = @{}
    foreach ($line in @($Policy.Settings)) {
        if ([string]$line -match '^\[(?<k>[^,]+),\s*(?<v>.*)\]$') { $map[$Matches.k.Trim().ToLower()] = $Matches.v.Trim() }
    }
    return $map
}

# ---------------------------------------------------------------- labels
$rawLabels = @(Get-Label)
$byGuid = @{}
foreach ($l in $rawLabels) { $byGuid[[string]$l.Guid] = $l }

$labels = foreach ($l in $rawLabels) {
    $parentName = $null
    if ($l.ParentId -and $byGuid.ContainsKey([string]$l.ParentId)) { $parentName = $byGuid[[string]$l.ParentId].Name }

    $enc = $null
    $encAction = Get-LabelAction $l 'encrypt'
    if ($encAction) {
        $rights = @()
        $defs = Get-ActionValue $encAction 'rightsdefinitions'
        if ($defs) {
            foreach ($part in ([string]$defs -split ';')) {
                $bits = $part -split ':', 2
                if ($bits.Count -eq 2) { $rights += [ordered]@{ who = $bits[0].Trim(); rights = $bits[1].Trim() } }
            }
        }
        $offline = Get-ActionValue $encAction 'offlineaccessdays'
        $expires = Get-ActionValue $encAction 'contentexpiredondateindaysornever'
        $protection = Get-ActionValue $encAction 'protectiontype'
        $enc = [ordered]@{
            enabled          = $true
            type             = $(if ($protection -eq 'userdefined') { 'userDefined' } else { 'template' })
            offlineDays      = $(if ($offline) { [int]$offline } else { $null })
            expiresAfterDays = $(if ($expires -and $expires -ne 'never') { [int]$expires } else { $null })
            rights           = $rights
        }
    }

    $marking = [ordered]@{ header = $null; footer = $null; watermark = $null }
    foreach ($raw in @($l.LabelActions)) {
        try { $a = $raw | ConvertFrom-Json } catch { continue }
        if ($a.Type -eq 'applycontentmarking') {
            $text = Get-ActionValue $a 'text'
            if ($a.SubType -eq 'header') { $marking.header = $text }
            if ($a.SubType -eq 'footer') { $marking.footer = $text }
        }
        if ($a.Type -eq 'applywatermarking') { $marking.watermark = Get-ActionValue $a 'text' }
    }

    $container = $null
    $grp = Get-LabelAction $l 'protectgroup'
    if ($grp) {
        $container = [ordered]@{
            privacy               = $(if ((Get-ActionValue $grp 'privacy') -eq 'private') { 'Private' } else { 'Public' })
            guestAccess           = ConvertTo-Bool (Get-ActionValue $grp 'allowaccesstoguestusers')
            externalSharing       = Get-ActionValue (Get-LabelAction $l 'protectsite') 'sharingcontroltype'
            unmanagedDeviceAccess = $null
        }
        if ((ConvertTo-Bool (Get-ActionValue $grp 'blockaccess')) -eq $true) { $container.unmanagedDeviceAccess = 'Blocked' }
        elseif ((ConvertTo-Bool (Get-ActionValue $grp 'allowlimitedaccess')) -eq $true) { $container.unmanagedDeviceAccess = 'Limited' }
        elseif ((ConvertTo-Bool (Get-ActionValue $grp 'allowfullaccess')) -eq $true) { $container.unmanagedDeviceAccess = 'Full' }
    }

    [ordered]@{
        name         = $l.Name
        displayName  = $l.DisplayName
        parent       = $parentName
        priority     = [int]$l.Priority
        tooltip      = $l.Tooltip
        description  = $l.Comment
        contentTypes = @(([string]$l.ContentType) -split ',\s*' | Where-Object { $_ })
        encryption   = $enc
        marking      = $marking
        container    = $container
    }
}

# ---------------------------------------------------------------- label policies
$policies = foreach ($p in @(Get-LabelPolicy)) {
    $s = ConvertFrom-PolicySettings $p
    $scope = [ordered]@{ type = 'All'; groups = @(); users = @() }
    $locations = @($p.ExchangeLocation)
    foreach ($loc in $locations) {
        $kind = [string]$loc.Type
        if ($kind -eq 'Group') { $scope.type = 'Group'; $scope.groups += [string]$loc.Name }
        elseif ($kind -eq 'IndividualResource') { $scope.type = 'Users'; $scope.users += [string]$loc.Name }
    }
    $defaultName = $null
    if ($s.ContainsKey('defaultlabelid') -and $byGuid.ContainsKey($s['defaultlabelid'])) { $defaultName = $byGuid[$s['defaultlabelid']].Name }
    [ordered]@{
        name                          = $p.Name
        scope                         = $scope
        labels                        = @($p.Labels | ForEach-Object { if ($byGuid.ContainsKey([string]$_)) { $byGuid[[string]$_].Name } else { [string]$_ } })
        defaultLabel                  = $defaultName
        mandatory                     = (ConvertTo-Bool $s['mandatory']) -eq $true
        requireDowngradeJustification = (ConvertTo-Bool $s['requiredowngradejustification']) -eq $true
        emailInheritAttachmentLabel   = ([string]$s['attachmentaction']).ToLower() -eq 'automatic'
        helpUrl                       = $s['customurl']
    }
}

# ---------------------------------------------------------------- auto-labeling policies
$auto = foreach ($p in @(Get-AutoSensitivityLabelPolicy)) {
    $mode = 'Disable'
    if ([string]$p.Mode -eq 'Enable') { $mode = 'Enable' }
    elseif ([string]$p.Mode -like 'TestWith*') { $mode = 'Simulation' }
    $locs = @()
    if ($p.ExchangeLocation)   { $locs += 'Exchange' }
    if ($p.SharePointLocation) { $locs += 'SharePoint' }
    if ($p.OneDriveLocation)   { $locs += 'OneDrive' }
    $rules = foreach ($r in @(Get-AutoSensitivityLabelRule -Policy $p.Name)) {
        foreach ($sit in @($r.ContentContainsSensitiveInformation)) {
            [ordered]@{ sit = [string]$sit.name; minCount = [int]$sit.mincount; minConfidence = [int]$sit.minconfidence }
        }
    }
    [ordered]@{
        name      = $p.Name
        label     = [string]$p.ApplySensitivityLabel
        mode      = $mode
        modeSince = ([datetime]$p.WhenChangedUTC).ToString('yyyy-MM-dd')   # the last change, used as the date the mode was set
        locations = $locs
        rules     = @($rules)
    }
}

# ---------------------------------------------------------------- tenant settings
$settings = [ordered]@{}
try { $settings.officeFilesInSharePointOneDrive = [bool](Get-SPOTenant).EnableAIPIntegration } catch { Write-Warning "SharePoint setting not read: $($_.Exception.Message)" }
try {
    $gs = Invoke-MgGraphRequest -Method GET -Uri 'https://graph.microsoft.com/v1.0/groupSettings'
    $unified = @($gs.value) | Where-Object { $_.displayName -eq 'Group.Unified' } | Select-Object -First 1
    $flag = $false
    if ($unified) {
        $v = @($unified.values) | Where-Object { $_.name -eq 'EnableMIPLabels' } | Select-Object -First 1
        if ($v) { $flag = ([string]$v.value).ToLower() -eq 'true' }
    }
    $settings.containerLabelsEnabled = $flag
} catch { Write-Warning "Container label setting not read: $($_.Exception.Message)" }
try { $settings.auditLogIngestion = [bool](Get-ExOnlineAdminAuditLogConfig).UnifiedAuditLogIngestionEnabled } catch { Write-Warning "Audit setting not read: $($_.Exception.Message)" }
try {
    $settings.superUserFeature = ([string](Get-AipServiceSuperUserFeature)).ToLower() -eq 'enabled'
    $settings.superUserRecoveryGroup = [string](Get-AipServiceSuperUserGroup)
} catch { Write-Warning "Super user setting not read: $($_.Exception.Message)" }
if ($LabelActivityToWorkspace) { $settings.labelActivityToWorkspace = $true }

$export = [ordered]@{
    tenant         = [ordered]@{ name = $TenantName; id = $null; collected = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ') }
    tenantSettings = $settings
    labels         = @($labels)
    policies       = @($policies)
    autoLabelPolicies = @($auto)
}
$export | ConvertTo-Json -Depth 8 | Set-Content -Path $OutFile -Encoding UTF8
Write-Host "Wrote $OutFile with $(@($labels).Count) labels, $(@($policies).Count) policies and $(@($auto).Count) auto-labeling policies."
