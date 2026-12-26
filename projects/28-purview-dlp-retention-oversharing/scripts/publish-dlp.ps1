<#
.SYNOPSIS
  Create the DLP policies, retention policies and retention labels from config/dlp-standard.json, and set
  the sharing settings you name. It prints every command and runs it only with -Apply.

.DESCRIPTION
  Production values are the default: the rules, counts, confidence, actions and periods come straight from
  the standard. A lab run cannot hurt users, for five reasons:
    1. Nothing is changed without -Apply. Without it the script prints what it would do.
    2. DLP policies are created in test mode without notices (TestWithoutNotifications). They log matches
       and block nothing. Pass -Enforce only after you have read the matches in the activity explorer.
    3. -PilotGroup builds a separate policy with -Pilot at the end of its name, for the mail and Teams messages
       of one group. SharePoint and OneDrive stay out. Enforcing the pilot policy never touches the full one.
       Use a distribution or mail-enabled security group, a Microsoft 365 group is not accepted.
    4. Retention policies that delete content are created disabled. Pass -EnableRetention to turn them on.
       A retention policy that deletes cannot be undone for the content it has deleted.
    5. Tenant sharing settings run only when named: -TenantControls SHR-02,SHR-03. SHR-01 breaks Anyone links
       that already exist, so read the Anyone link count from the oversharing report first.
  The rule that blocks labelled content needs the labels from project 27. The script skips it and says
  so when a label does not exist. Custom sensitive information types must also exist first.
  Running it again is safe. What exists is reported as EXISTS and left alone, missing rules are added, -Enforce
  switches an existing policy on and -EnableRetention enables an existing retention policy. A changed rule in
  the standard is not pushed to an existing rule: remove the rule first, or change it in the portal.
  With -Apply the script stops if the alert address is still the example domain.

  Connect first: Connect-IPPSSession (and Connect-SPOService and Connect-ExchangeOnline -Prefix ExOnline for
  the tenant controls).

  Written from the cmdlet documentation and not run. Check each parameter in a lab tenant first. The
  NotifyUser values and the label condition are the parts most likely to need a fix.

.EXAMPLE
  ./publish-dlp.ps1 -Policies DLP-P1,DLP-P3 -AlertAddress soc@contoso-lab.example                    # preview
  ./publish-dlp.ps1 -Policies DLP-P1,DLP-P3 -AlertAddress soc@contoso-lab.example -Apply             # test mode
  ./publish-dlp.ps1 -Policies DLP-P1 -AlertAddress soc@contoso-lab.example -Enforce -Apply            # after review
  ./publish-dlp.ps1 -Retention -ReviewerEmail records@contoso-lab.example -Apply                      # disabled
  ./publish-dlp.ps1 -TenantControls SHR-02,SHR-03,SHR-04 -Apply                                      # sharing
#>
[CmdletBinding()]
param(
    [string]$Standard = (Join-Path $PSScriptRoot '..\config\dlp-standard.json'),
    [ValidateSet('DLP-P1', 'DLP-P2', 'DLP-P3', 'DLP-P4')][string[]]$Policies,
    [string]$PilotGroup,
    [string]$AlertAddress,
    [switch]$Enforce,
    [switch]$Retention,
    [switch]$EnableRetention,
    [switch]$PublishLabels,
    [string]$ReviewerEmail,
    [ValidateSet('SHR-01', 'SHR-02', 'SHR-03', 'SHR-04', 'SHR-05', 'OPS-01')][string[]]$TenantControls,
    [string[]]$AllowedDomains,
    [switch]$Apply
)

$ErrorActionPreference = 'Stop'
$std = Get-Content -Raw -Path $Standard | ConvertFrom-Json

function Show-Step {
    param([string]$Cmdlet, [hashtable]$Params)
    $pairs = foreach ($k in ($Params.Keys | Sort-Object)) { "-$k '$($Params[$k] | ConvertTo-Json -Compress -Depth 8)'" }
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

# Existing objects by name. The cmdlets only exist after Connect-IPPSSession, so a preview without a connection
# shows everything as new. A failed read stops the script: it must not look like an empty tenant.
function Get-Existing {
    param([string]$Cmdlet)
    $found = @{}
    if ($Apply -or (Get-Command $Cmdlet -ErrorAction SilentlyContinue)) {
        foreach ($o in @(& $Cmdlet)) { if ($o) { $found[[string]$o.Name] = $o } }
    }
    return $found
}

# ---------------------------------------------------------------- 1. DLP policies and rules (test mode unless -Enforce)
if ($Policies) {
    Write-Host '== DLP policies'
    if ($Apply -and -not $AlertAddress) { throw 'Rules raise alerts. Pass -AlertAddress, the address of the compliance mailbox.' }
    if ($Apply -and $AlertAddress -match 'contoso\.example') { throw 'Replace the example alert address before -Apply.' }
    $ids = @{ 'DLP-P1' = 'Contoso-DLP-Payment-Cards'; 'DLP-P2' = 'Contoso-DLP-Customer-PII'; 'DLP-P3' = 'Contoso-DLP-Patient-Information'; 'DLP-P4' = 'Contoso-DLP-Labelled-Content' }
    $livePolicies = Get-Existing 'Get-DlpCompliancePolicy'
    $liveRules = Get-Existing 'Get-DlpComplianceRule'
    $suffix = ''
    if ($PilotGroup) { $suffix = '-Pilot' }
    foreach ($id in $Policies) {
        $pol = $std.dlpPolicies | Where-Object { $_.name -eq $ids[$id] }
        $p = @{ Name = "$($pol.name)$suffix"; Comment = "From the data protection standard, $($pol.id)" }
        if ($PilotGroup) {
            if ($pol.locations -contains 'Exchange') { $p.ExchangeLocation = 'All'; $p.ExchangeSenderMemberOf = $PilotGroup }
            if ($pol.locations -contains 'Teams')    { $p.TeamsLocation = $PilotGroup }
        } else {
            if ($pol.locations -contains 'Exchange')   { $p.ExchangeLocation = 'All' }
            if ($pol.locations -contains 'SharePoint') { $p.SharePointLocation = 'All' }
            if ($pol.locations -contains 'OneDrive')   { $p.OneDriveLocation = 'All' }
            if ($pol.locations -contains 'Teams')      { $p.TeamsLocation = 'All' }
        }
        $current = $livePolicies[$p.Name]
        if (-not $current) {
            # Created in test mode first, so nothing is enforced before all rules exist.
            $p.Mode = 'TestWithoutNotifications'
            Invoke-Step 'New-DlpCompliancePolicy' $p
        } else { Write-Host "EXISTS  $($p.Name), mode $($current.Mode)" }
        $skipped = 0
        foreach ($r in $pol.rules) {
            $q = @{ Name = "$($r.name)$suffix"; Policy = $p.Name; ReportSeverityLevel = $r.severity }
            if ($liveRules.ContainsKey($q.Name)) { Write-Host "EXISTS  $($q.Name)"; continue }
            if ($r.audience -eq 'external') { $q.AccessScope = 'NotInOrganization' }
            if ($r.audience -eq 'internal') { $q.AccessScope = 'InOrganization' }
            if ($r.sit) {
                $sit = $std.sensitiveInfoTypes | Where-Object { $_.id -eq $r.sit }
                if ($Apply -and -not (Get-DlpSensitiveInformationType -Identity $sit.name -ErrorAction SilentlyContinue)) {
                    Write-Warning "Skipping $($r.id): the sensitive information type '$($sit.name)' does not exist yet."
                    $skipped++
                    continue
                }
                $cond = @{ Name = $sit.name; minCount = [string]$r.minCount; minConfidence = [string]$r.minConfidence }
                if ($r.maxCount) { $cond.maxCount = [string]$r.maxCount }
                $q.ContentContainsSensitiveInformation = @($cond)
            } else {
                $guid = '<GUID of the label>'
                if ($Apply) { $guid = [string](Get-Label -Identity $r.label -ErrorAction SilentlyContinue).Guid }
                if (-not $guid) {
                    Write-Warning "Skipping $($r.id): the label '$($r.label)' does not exist. Build the labels in project 27 first."
                    $skipped++
                    continue
                }
                $q.ContentContainsSensitiveInformation = @(@{ operator = 'And'; groups = @(@{ operator = 'Or'; name = 'Default'; labels = @(@{ name = $guid; type = 'Sensitivity' }) }) })
            }
            if ($r.action -in 'block', 'block_override') {
                # PerUser blocks the outsiders. All would also lock colleagues out of a file shared with one of them.
                $q.BlockAccess = $true
                $q.BlockAccessScope = 'All'
                if ($r.audience -eq 'external') { $q.BlockAccessScope = 'PerUser' }
            }
            if ($r.action -eq 'block_override') { $q.NotifyAllowOverride = 'WithJustification' }
            if ($r.notifyUser) { $q.NotifyUser = @('Owner', 'LastModifier') }
            if ($r.alert) { $q.GenerateAlert = $AlertAddress }
            Invoke-Step 'New-DlpComplianceRule' $q
        }
        if ($Enforce -and $skipped) {
            Write-Warning "$($p.Name) stays in its current mode: $skipped rule(s) were skipped. Fix that and run it again."
        } elseif ($Enforce -and "$($current.Mode)" -ne 'Enable') {
            Invoke-Step 'Set-DlpCompliancePolicy' @{ Identity = $p.Name; Mode = 'Enable' }
        }
    }
    Write-Host 'Add the policy help link (the standard helpUrl) in the portal. Read the matches before you use -Enforce.'
}

# ---------------------------------------------------------------- 2. retention policies and labels
if ($Retention) {
    Write-Host '== Retention'
    if ($Apply -and -not $ReviewerEmail) { throw 'Record labels use a disposition review. Pass -ReviewerEmail, the records team mailbox.' }
    if ($Apply -and $ReviewerEmail -match 'contoso\.example') { throw 'Replace the example reviewer address before -Apply.' }
    $livePolicies = Get-Existing 'Get-RetentionCompliancePolicy'
    $liveLabels = Get-Existing 'Get-ComplianceTag'
    foreach ($rp in $std.retention.policies) {
        $deletes = $rp.action -in 'Delete', 'KeepAndDelete'
        $enabled = (-not $deletes) -or $EnableRetention
        $p = @{ Name = $rp.name; Enabled = [bool]$enabled }
        if ($rp.locations -contains 'Exchange')     { $p.ExchangeLocation = 'All' }
        if ($rp.locations -contains 'SharePoint')   { $p.SharePointLocation = 'All' }
        if ($rp.locations -contains 'OneDrive')     { $p.OneDriveLocation = 'All' }
        if ($rp.locations -contains 'TeamsChat')    { $p.TeamsChatLocation = 'All' }
        if ($rp.locations -contains 'TeamsChannel') { $p.TeamsChannelLocation = 'All' }
        $current = $livePolicies[$rp.name]
        if (-not $current) {
            Invoke-Step 'New-RetentionCompliancePolicy' $p
        } elseif ($EnableRetention -and $current.Enabled -eq $false) {
            Invoke-Step 'Set-RetentionCompliancePolicy' @{ Identity = $rp.name; Enabled = $true }
        } else { Write-Host "EXISTS  $($rp.name), enabled $($current.Enabled)" }
        if ($current -and @(Get-RetentionComplianceRule -Policy $rp.name)) { continue }
        $r = @{ Name = "$($rp.id) rule"; Policy = $rp.name; RetentionDuration = [int]$rp.durationDays
                RetentionComplianceAction = $rp.action; ExpirationDateOption = 'CreationAgeInDays' }
        Invoke-Step 'New-RetentionComplianceRule' $r
    }
    foreach ($rl in $std.retention.labels) {
        if ($liveLabels.ContainsKey($rl.name)) { Write-Host "EXISTS  $($rl.name)"; continue }
        $t = @{ Name = $rl.name; RetentionDuration = [int]$rl.durationDays; RetentionAction = $rl.action
                RetentionType = 'CreationAgeInDays'; IsRecordLabel = [bool]$rl.record }
        if ($rl.dispositionReview) { $t.ReviewerEmail = @($ReviewerEmail) }
        Invoke-Step 'New-ComplianceTag' $t
    }
    if ($PublishLabels) {
        $pub = @{ Name = 'Contoso-Retention-Labels-Published'; ExchangeLocation = 'All'; SharePointLocation = 'All'; OneDriveLocation = 'All' }
        $live = @()
        if (-not $livePolicies.ContainsKey($pub.Name)) { Invoke-Step 'New-RetentionCompliancePolicy' $pub }
        else {
            Write-Host "EXISTS  $($pub.Name)"
            $live = @(Get-RetentionComplianceRule -Policy $pub.Name | ForEach-Object { "$($_.PublishComplianceTag)" -split ',' } | ForEach-Object { $_.Trim() })
        }
        # A rule publishes one label and takes no name.
        foreach ($rl in $std.retention.labels) {
            if ($live -contains $rl.name) { continue }
            Invoke-Step 'New-RetentionComplianceRule' @{ Policy = $pub.Name; PublishComplianceTag = $rl.name }
        }
    } else {
        Write-Host 'Labels are created but not published. Pass -PublishLabels when you want people to see them.'
    }
}

# ---------------------------------------------------------------- 3. tenant settings, only the ones you name
$TenantSteps = @(
    @{ Id = 'SHR-01'; Text = 'Stop Anyone links (existing Anyone links stop working)'
       Run = { Set-SPOTenant -SharingCapability ExternalUserSharingOnly } },
    @{ Id = 'SHR-02'; Text = 'Make the default sharing link go to specific people'
       Run = { Set-SPOTenant -DefaultSharingLinkType Direct } },
    @{ Id = 'SHR-03'; Text = 'Stop offering Everyone except external users in the people picker'
       Run = { Set-SPOTenant -ShowEveryoneExceptExternalUsersClaim $false } },
    @{ Id = 'SHR-04'; Text = 'Expire guest access after 90 days'
       Run = { Set-SPOTenant -ExternalUserExpirationRequired $true -ExternalUserExpireInDays 90 } },
    @{ Id = 'SHR-05'; Text = 'Limit external sharing to a list of domains'
       Run = { Set-SPOTenant -SharingDomainRestrictionMode AllowList -SharingAllowedDomainList ($AllowedDomains -join ' ') } },
    @{ Id = 'OPS-01'; Text = 'Turn on unified audit log ingestion'
       Run = { Set-AdminAuditLogConfig -UnifiedAuditLogIngestionEnabled $true } }
)
if ($TenantControls) {
    Write-Host '== Tenant settings'
    foreach ($step in @($TenantSteps | Where-Object { $TenantControls -contains $_.Id })) {
        if ($step.Id -eq 'SHR-05' -and -not $AllowedDomains) { throw 'SHR-05 needs -AllowedDomains, the partner domains people may share with.' }
        if ($Apply) { Write-Host "APPLY   $($step.Id) $($step.Text)"; & $step.Run }
        else { Write-Host "PREVIEW $($step.Id) $($step.Text): $($step.Run.ToString().Trim())" }
    }
}

if (-not $Apply) { Write-Host "`nPreview only. Nothing was changed. Add -Apply to run these commands." }
