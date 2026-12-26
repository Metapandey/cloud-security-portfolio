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
    3. -PilotGroup limits Exchange and Teams to one group and leaves SharePoint and OneDrive out, because a
       group cannot scope those two. Leave the policy in test mode until you widen it.
    4. Retention policies that delete content are created disabled. Pass -EnableRetention to turn them on.
       A retention policy that deletes cannot be undone for the content it has deleted.
    5. Tenant sharing settings run only when named: -TenantControls SHR-02,SHR-03. SHR-01 breaks Anyone links
       that already exist, so read the Anyone link count from the oversharing report first.
  The rule that blocks labelled content needs the labels from project 27. The script skips it and says
  so when a label does not exist. Custom sensitive information types must also exist first.
  With -Apply the script stops if the alert address is still the example domain.

  Connect first: Connect-IPPSSession (and Connect-SPOService and Connect-ExchangeOnline -Prefix ExOnline for
  the tenant controls).

  Written from the cmdlet documentation and not run. Check each parameter in a lab tenant first. The shape
  of ContentContainsSensitiveInformation, the NotifyUser values and the way a label condition is attached
  to a rule are the parts most likely to need a fix.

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
    $pairs = foreach ($k in ($Params.Keys | Sort-Object)) { "-$k '$($Params[$k] | ConvertTo-Json -Compress -Depth 4)'" }
    Write-Host ("{0} {1}" -f $Cmdlet, ($pairs -join ' '))
}

function Invoke-Step {
    param([string]$Cmdlet, [hashtable]$Params)
    if ($Apply) {
        Write-Host "APPLY   $Cmdlet $($Params['Name'])"
        & $Cmdlet @Params
    } else {
        Write-Host -NoNewline 'PREVIEW '
        Show-Step $Cmdlet $Params
    }
}

# ---------------------------------------------------------------- 1. DLP policies and rules (test mode unless -Enforce)
if ($Policies) {
    Write-Host '== DLP policies'
    if ($Apply -and -not $AlertAddress) { throw 'Rules raise alerts. Pass -AlertAddress, the address of the compliance mailbox.' }
    if ($Apply -and $AlertAddress -match 'contoso\.example') { throw 'Replace the example alert address before -Apply.' }
    $mode = 'TestWithoutNotifications'
    if ($Enforce) { $mode = 'Enable' }
    $ids = @{ 'DLP-P1' = 'Contoso-DLP-Payment-Cards'; 'DLP-P2' = 'Contoso-DLP-Customer-PII'; 'DLP-P3' = 'Contoso-DLP-Patient-Information'; 'DLP-P4' = 'Contoso-DLP-Labelled-Content' }
    foreach ($id in $Policies) {
        $pol = $std.dlpPolicies | Where-Object { $_.name -eq $ids[$id] }
        $p = @{ Name = $pol.name; Mode = $mode; Comment = "From the data protection standard, $($pol.id)" }
        if ($PilotGroup) {
            if ($pol.locations -contains 'Exchange') { $p.ExchangeLocation = $PilotGroup }
            if ($pol.locations -contains 'Teams')    { $p.TeamsLocation = $PilotGroup }
        } else {
            if ($pol.locations -contains 'Exchange')   { $p.ExchangeLocation = 'All' }
            if ($pol.locations -contains 'SharePoint') { $p.SharePointLocation = 'All' }
            if ($pol.locations -contains 'OneDrive')   { $p.OneDriveLocation = 'All' }
            if ($pol.locations -contains 'Teams')      { $p.TeamsLocation = 'All' }
        }
        Invoke-Step 'New-DlpCompliancePolicy' $p
        foreach ($r in $pol.rules) {
            $q = @{ Name = $r.name; Policy = $pol.name; ReportSeverityLevel = $r.severity }
            if ($r.audience -eq 'external') { $q.AccessScope = 'NotInOrganization' }
            if ($r.audience -eq 'internal') { $q.AccessScope = 'InOrganization' }
            if ($r.sit) {
                $sit = $std.sensitiveInfoTypes | Where-Object { $_.id -eq $r.sit }
                if ($Apply -and -not (Get-DlpSensitiveInformationType -Identity $sit.name -ErrorAction SilentlyContinue)) {
                    Write-Warning "Skipping $($r.id): the sensitive information type '$($sit.name)' does not exist yet."
                    continue
                }
                $cond = @{ Name = $sit.name; minCount = [string]$r.minCount; minConfidence = [string]$r.minConfidence }
                if ($r.maxCount) { $cond.maxCount = [string]$r.maxCount }
                $q.ContentContainsSensitiveInformation = @($cond)
            } else {
                if ($Apply -and -not (Get-Label -Identity $r.label -ErrorAction SilentlyContinue)) {
                    Write-Warning "Skipping $($r.id): the label '$($r.label)' does not exist. Build the labels in project 27 first."
                    continue
                }
                $q.ContentContainsSensitiveInformation = @(@{ Name = $r.label; labels = $true })   # check this shape in your tenant
            }
            if ($r.action -in 'block', 'block_override') { $q.BlockAccess = $true; $q.BlockAccessScope = 'All' }
            if ($r.action -eq 'block_override') { $q.NotifyAllowOverride = 'WithJustification' }
            if ($r.notifyUser) { $q.NotifyUser = @('Owner', 'LastModifier') }
            if ($r.alert) { $q.GenerateAlert = $AlertAddress }
            Invoke-Step 'New-DlpComplianceRule' $q
        }
    }
    Write-Host 'Add the policy help link (the standard helpUrl) in the portal. Read the matches before you use -Enforce.'
}

# ---------------------------------------------------------------- 2. retention policies and labels
if ($Retention) {
    Write-Host '== Retention'
    if ($Apply -and -not $ReviewerEmail) { throw 'Record labels use a disposition review. Pass -ReviewerEmail, the records team mailbox.' }
    if ($Apply -and $ReviewerEmail -match 'contoso\.example') { throw 'Replace the example reviewer address before -Apply.' }
    foreach ($rp in $std.retention.policies) {
        $deletes = $rp.action -in 'Delete', 'KeepAndDelete'
        $enabled = (-not $deletes) -or $EnableRetention
        $p = @{ Name = $rp.name; Enabled = [bool]$enabled }
        if ($rp.locations -contains 'Exchange')     { $p.ExchangeLocation = 'All' }
        if ($rp.locations -contains 'SharePoint')   { $p.SharePointLocation = 'All' }
        if ($rp.locations -contains 'OneDrive')     { $p.OneDriveLocation = 'All' }
        if ($rp.locations -contains 'TeamsChat')    { $p.TeamsChatLocation = 'All' }
        if ($rp.locations -contains 'TeamsChannel') { $p.TeamsChannelLocation = 'All' }
        Invoke-Step 'New-RetentionCompliancePolicy' $p
        $r = @{ Name = "$($rp.id) rule"; Policy = $rp.name; RetentionDuration = [int]$rp.durationDays
                RetentionComplianceAction = $rp.action; ExpirationDateOption = 'CreationAgeInDays' }
        Invoke-Step 'New-RetentionComplianceRule' $r
    }
    foreach ($rl in $std.retention.labels) {
        $t = @{ Name = $rl.name; RetentionDuration = [int]$rl.durationDays; RetentionAction = $rl.action
                RetentionType = 'CreationAgeInDays'; IsRecordLabel = [bool]$rl.record }
        if ($rl.dispositionReview) { $t.ReviewerEmail = @($ReviewerEmail) }
        Invoke-Step 'New-ComplianceTag' $t
    }
    if ($PublishLabels) {
        $pub = @{ Name = 'Contoso-Retention-Labels-Published'; ExchangeLocation = 'All'; SharePointLocation = 'All'; OneDriveLocation = 'All' }
        Invoke-Step 'New-RetentionCompliancePolicy' $pub
        $rule = @{ Name = 'Publish retention labels'; Policy = $pub.Name; PublishComplianceTag = @($std.retention.labels | ForEach-Object { $_.name }) }
        Invoke-Step 'New-RetentionComplianceRule' $rule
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
