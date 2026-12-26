<#
.SYNOPSIS
  Build the label taxonomy, publish it to a group and set up auto-labeling, all from config/label-standard.json.
  It prints every command and runs it only with -Apply.

.DESCRIPTION
  Production values are the default: encryption, markings, mandatory labeling and downgrade justification
  come straight from the standard. A lab run cannot hurt users, for three reasons:
    1. Nothing is changed without -Apply. Without it the script prints what it would do.
    2. Labels are created but not published. A label that is in no policy is invisible to users.
       A policy is created only when you pass -Publish and -PolicyGroup, and then only for that group.
    3. Auto-labeling policies are created in simulation (TestWithoutNotifications). They change no file.
       Pass -EnforceAutoLabel only after you have read the simulation results.
  The standard holds the example domains contoso.example and partner.example in the rights of encrypted
  labels. With -Apply the script stops unless you pass -OrgDomain and -PartnerDomain to replace them.

  Running it again is safe. What already exists is reported as EXISTS and left alone. Add -UpdateExisting to
  bring existing labels, the published policy and the auto-labeling rules in line with the standard. Preview it
  first: a change to encryption or markings reaches every new file that gets the label. Labels missing from a
  published policy are added, labels and groups are never removed. -EnforceAutoLabel turns on the auto-labeling
  policies that the simulation run created.

  Tenant settings are separate and run only when named: -TenantControls PRO-05,PRO-06,OPS-01

  Written from the cmdlet documentation and not run. Check each parameter in a lab tenant first. The policy
  Settings keys and the Type of the AdvancedSettings values are the parts most likely to need a fix.
  Custom sensitive information types must exist before the auto-labeling rules that use them. The script
  skips a rule whose type is missing and says so. Create the types from the sensitiveInfoTypes list in the
  standard, in the Microsoft Purview portal.

  Connect first: Connect-IPPSSession (and Connect-AipService, Connect-SPOService for the tenant controls).

.EXAMPLE
  ./publish-labels.ps1 -OrgDomain contoso-lab.example -PartnerDomain fabrikam-lab.example                       # preview labels
  ./publish-labels.ps1 -OrgDomain contoso-lab.example -PartnerDomain fabrikam-lab.example -Apply                # create labels
  ./publish-labels.ps1 -Publish Pilot -PolicyGroup labels-pilot@contoso-lab.example -Apply              # publish to the pilot group
  ./publish-labels.ps1 -AutoLabel -Apply                                                        # auto-labeling in simulation
  ./publish-labels.ps1 -OrgDomain contoso-lab.example -PartnerDomain fabrikam-lab.example -UpdateExisting       # preview changes to existing labels
#>
[CmdletBinding()]
param(
    [string]$Standard = (Join-Path $PSScriptRoot '..\config\label-standard.json'),
    [ValidateSet('None', 'Pilot', 'AllStaff', 'Contractors')][string]$Publish = 'None',
    [string]$PolicyGroup,
    [string]$OrgDomain,
    [string]$PartnerDomain,
    [switch]$AutoLabel,
    [switch]$EnforceAutoLabel,
    [switch]$UpdateExisting,
    [ValidateSet('PRO-05', 'PRO-06', 'OPS-01')][string[]]$TenantControls,
    [string]$SuperUserGroup,
    [switch]$Apply
)

$ErrorActionPreference = 'Stop'
$std = Get-Content -Raw -Path $Standard | ConvertFrom-Json

function Show-Step {
    param([string]$Cmdlet, [hashtable]$Params)
    $pairs = foreach ($k in ($Params.Keys | Sort-Object)) { "-$k '$($Params[$k])'" }
    Write-Host ("{0} {1}" -f $Cmdlet, ($pairs -join ' '))
}

function Invoke-Step {
    param([string]$Cmdlet, [hashtable]$Params)
    if ($Apply) {
        Write-Host "APPLY   $Cmdlet $($Params['Name'])$($Params['Identity'])"
        & $Cmdlet @Params
    } else {
        Write-Host -NoNewline 'PREVIEW '
        Show-Step $Cmdlet $Params
    }
}

# Existing objects by name. The cmdlets only exist after Connect-IPPSSession, so a preview without a
# connection shows everything as new. A failed read stops the script: it must not look like an empty tenant.
function Get-Existing {
    param([string]$Cmdlet)
    $found = @{}
    if ($Apply -or (Get-Command $Cmdlet -ErrorAction SilentlyContinue)) {
        foreach ($o in @(& $Cmdlet)) { if ($o) { $found[[string]$o.Name] = $o } }
    }
    return $found
}

function Resolve-Domain {
    param([string]$Text)
    if ($Text -match 'contoso\.example|partner\.example') {
        if ($OrgDomain -and $PartnerDomain) {
            return $Text.Replace('contoso.example', $OrgDomain).Replace('partner.example', $PartnerDomain)
        }
        if ($Apply) { throw 'The standard holds example domains. Pass -OrgDomain and -PartnerDomain before -Apply.' }
    }
    return $Text
}

# ---------------------------------------------------------------- 1. labels from the taxonomy (never published here)
Write-Host '== Labels'
# The standard holds placeholder domains. Writing those into an existing encrypted label would take away
# everyone's access to newly protected files, so an update needs the real ones.
if ($UpdateExisting -and -not ($OrgDomain -and $PartnerDomain)) {
    throw '-UpdateExisting needs -OrgDomain and -PartnerDomain, so encryption rights keep the real domains.'
}
$existing = Get-Existing 'Get-Label'
foreach ($l in $std.taxonomy) {
    $update = $existing.ContainsKey($l.name)
    if ($update -and -not $UpdateExisting) { Write-Host "EXISTS  $($l.name)"; continue }
    $p = @{
        Name        = $l.name
        DisplayName = $l.displayName
        Tooltip     = $l.tooltip
        Comment     = $l.description
        ContentType = ($l.contentTypes -join ', ')
    }
    if ($l.parent) { $p.ParentId = $l.parent }
    if ($l.marking.footer) { $p.ApplyContentMarkingFooterEnabled = $true; $p.ApplyContentMarkingFooterText = $l.marking.footer }
    if ($l.marking.header) { $p.ApplyContentMarkingHeaderEnabled = $true; $p.ApplyContentMarkingHeaderText = $l.marking.header }
    if ($l.marking.watermark) { $p.ApplyWaterMarkingEnabled = $true; $p.ApplyWaterMarkingText = $l.marking.watermark }
    if ($l.encryption -and $l.encryption.enabled) {
        $p.EncryptionEnabled = $true
        $p.EncryptionOfflineAccessDays = [int]$l.encryption.offlineDays
        $p.EncryptionContentExpiredOnDateInDaysOrNever = 'Never'
        if ($l.encryption.type -eq 'userDefined') {
            $p.EncryptionProtectionType = 'UserDefined'
            $p.EncryptionPromptUser = $true
        } else {
            $p.EncryptionProtectionType = 'Template'
            $defs = foreach ($r in $l.encryption.rights) { "$(Resolve-Domain $r.who):$($r.rights)" }
            $p.EncryptionRightsDefinitions = ($defs -join ';')
        }
    }
    if ($l.container) {
        $p.SiteAndGroupProtectionEnabled = $true
        $p.SiteAndGroupProtectionPrivacy = $l.container.privacy
        $p.SiteAndGroupProtectionAllowAccessToGuestUsers = [bool]$l.container.guestAccess
        $p.SiteExternalSharingControlType = $l.container.externalSharing
        switch ($l.container.unmanagedDeviceAccess) {
            'Full'    { $p.SiteAndGroupProtectionAllowFullAccess = $true }
            'Limited' { $p.SiteAndGroupProtectionAllowLimitedAccess = $true }
            'Blocked' { $p.SiteAndGroupProtectionBlockAccess = $true }
        }
    }
    if ($update) {
        # Set-Label keeps whatever is not named, so what the standard no longer has is switched off by name.
        # A label is not moved to another parent here.
        $p.Remove('Name'); $p.Remove('ParentId')
        $p.Identity = $l.name
        foreach ($off in 'ApplyContentMarkingFooterEnabled', 'ApplyContentMarkingHeaderEnabled', 'ApplyWaterMarkingEnabled',
                         'EncryptionEnabled', 'SiteAndGroupProtectionEnabled') {
            if (-not $p.ContainsKey($off)) { $p[$off] = $false }
        }
        if ($l.container) {
            foreach ($off in 'SiteAndGroupProtectionAllowFullAccess', 'SiteAndGroupProtectionAllowLimitedAccess', 'SiteAndGroupProtectionBlockAccess') {
                if (-not $p.ContainsKey($off)) { $p[$off] = $false }
            }
        }
        Invoke-Step 'Set-Label' $p
    } else {
        Invoke-Step 'New-Label' $p
    }
}

# ---------------------------------------------------------------- 2. publishing: one policy, one group, only when asked
if ($Publish -ne 'None') {
    Write-Host "== Publish ($Publish)"
    if (-not $PolicyGroup) { throw '-Publish needs -PolicyGroup, the address of a mail-enabled security group.' }
    $ringName = @{ Pilot = 'Contoso-Labels-Pilot'; AllStaff = 'Contoso-Labels-AllStaff'; Contractors = 'Contoso-Labels-Contractors' }[$Publish]
    $pol = $std.publishing.policies | Where-Object { $_.name -eq $ringName }
    $labelNames = @($std.taxonomy | ForEach-Object { $_.name })
    if ($pol.labels -ne 'all') { $labelNames = @($pol.labels) }
    $defaultGuid = '<guid of ' + $pol.defaultLabel + '>'
    if ($Apply) { $defaultGuid = [string](Get-Label -Identity $pol.defaultLabel).Guid }
    $settings = @{
        mandatory                     = ([string]$pol.mandatory).ToLower()
        requiredowngradejustification = ([string]$pol.requireDowngradeJustification).ToLower()
        defaultlabelid                = $defaultGuid
    }
    $advanced = @{}
    if ($pol.emailInheritAttachmentLabel) { $advanced.AttachmentAction = 'Automatic' }
    $p = @{
        Name             = $pol.name
        Labels           = $labelNames
        ExchangeLocation = $PolicyGroup
        Settings         = $settings
        AdvancedSettings = $advanced
    }
    $current = (Get-Existing 'Get-LabelPolicy')[$pol.name]
    if (-not $current) {
        Invoke-Step 'New-LabelPolicy' $p
    } elseif (-not $UpdateExisting) {
        Write-Host "EXISTS  $($pol.name). Nothing changed. Add -UpdateExisting to bring it in line with the standard."
    } else {
        $u = @{ Identity = $pol.name; Settings = $settings; AdvancedSettings = $advanced }
        $have = @($current.Labels | ForEach-Object { [string]$_ })
        # The policy may list its labels by name or by GUID.
        $add = @($labelNames | Where-Object { $have -notcontains $_ -and $have -notcontains [string]$existing[$_].Guid })
        if ($add) { $u.AddLabels = $add }
        Invoke-Step 'Set-LabelPolicy' $u
        Write-Host "The policy keeps the groups it has. $PolicyGroup was not added."
    }
    Write-Host 'Add the policy help link (the standard helpUrl) in the portal. Labels reach clients within 24 hours.'
}

# ---------------------------------------------------------------- 3. auto-labeling, simulation unless -EnforceAutoLabel
if ($AutoLabel) {
    Write-Host '== Auto-labeling'
    $mode = 'TestWithoutNotifications'
    if ($EnforceAutoLabel) { $mode = 'Enable' }
    $livePolicies = Get-Existing 'Get-AutoSensitivityLabelPolicy'
    $liveRules = Get-Existing 'Get-AutoSensitivityLabelRule'
    $workloads = @{ Exchange = 'Exchange'; SharePoint = 'SharePoint'; OneDrive = 'OneDriveForBusiness' }
    foreach ($a in $std.autoLabeling) {
        $sit = $std.sensitiveInfoTypes | Where-Object { $_.id -eq $a.sit }
        if ($Apply -and -not (Get-DlpSensitiveInformationType -Identity $sit.name -ErrorAction SilentlyContinue)) {
            Write-Warning "Skipping $($a.name): the sensitive information type '$($sit.name)' does not exist yet."
            continue
        }
        $p = @{ Name = $a.name; ApplySensitivityLabel = $a.label; Mode = $mode }
        if ($a.locations -contains 'Exchange')   { $p.ExchangeLocation = 'All' }
        if ($a.locations -contains 'SharePoint') { $p.SharePointLocation = 'All' }
        if ($a.locations -contains 'OneDrive')   { $p.OneDriveLocation = 'All' }
        $current = $livePolicies[$a.name]
        if (-not $current) {
            Invoke-Step 'New-AutoSensitivityLabelPolicy' $p
        } else {
            $u = @{ Identity = $a.name }
            # Only ever from simulation to on. Without -EnforceAutoLabel a live policy is left as it is.
            if ($EnforceAutoLabel -and [string]$current.Mode -ne 'Enable') { $u.Mode = 'Enable' }
            if ($UpdateExisting) { $u.ApplySensitivityLabel = $a.label }
            if ($u.Count -gt 1) { Invoke-Step 'Set-AutoSensitivityLabelPolicy' $u } else { Write-Host "EXISTS  $($a.name)" }
        }
        foreach ($loc in $a.locations) {
            $r = @{
                Name     = "$($a.id) $loc"
                Policy   = $a.name
                Workload = $workloads[$loc]
                ContentContainsSensitiveInformation = @{ name = $sit.name; mincount = [string]$a.minCount; minconfidence = [string]$a.minConfidence }
            }
            if (-not $liveRules.ContainsKey($r.Name)) {
                Invoke-Step 'New-AutoSensitivityLabelRule' $r
            } elseif ($UpdateExisting) {
                Invoke-Step 'Set-AutoSensitivityLabelRule' @{
                    Identity = $r.Name; Workload = $r.Workload
                    ContentContainsSensitiveInformation = $r.ContentContainsSensitiveInformation
                }
            } else { Write-Host "EXISTS  $($r.Name)" }
        }
    }
}

# ---------------------------------------------------------------- 4. tenant settings, only the ones you name
$TenantSteps = @(
    @{ Id = 'PRO-05'; Text = 'Enable the super user feature and name the recovery group'
       Run = { Enable-AipServiceSuperUserFeature; Set-AipServiceSuperUserGroup -GroupEmailAddress $SuperUserGroup } },
    @{ Id = 'PRO-06'; Text = 'Turn on sensitivity labels for Office files in SharePoint and OneDrive'
       Run = { Set-SPOTenant -EnableAIPIntegration $true } },
    @{ Id = 'OPS-01'; Text = 'Turn on unified audit log ingestion'
       Run = { Set-AdminAuditLogConfig -UnifiedAuditLogIngestionEnabled $true } }
)
if ($TenantControls) {
    Write-Host '== Tenant settings'
    foreach ($step in @($TenantSteps | Where-Object { $TenantControls -contains $_.Id })) {
        if ($step.Id -eq 'PRO-05' -and -not $SuperUserGroup) { throw 'PRO-05 needs -SuperUserGroup, the address of the recovery group.' }
        if ($Apply) { Write-Host "APPLY   $($step.Id) $($step.Text)"; & $step.Run }
        else { Write-Host "PREVIEW $($step.Id) $($step.Text): $($step.Run.ToString().Trim())" }
    }
}

if (-not $Apply) { Write-Host "`nPreview only. Nothing was changed. Add -Apply to run these commands." }
