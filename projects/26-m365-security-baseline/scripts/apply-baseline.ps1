<#
.SYNOPSIS
  Applies the baseline settings that are safe to script. Prints what it would do unless -Apply is given.

.DESCRIPTION
  Production values are the default, but nothing changes in a tenant until you add -Apply. Without it the
  script only prints the command for each control, so a lab run cannot break anything. Controls that need a
  decision (a partner domain list, DNS records, recipient scope, reviewers) are not scripted here. They are
  marked "manual" in config/baseline-standard.json and are covered in runbooks/03-roll-out-by-ring.md.

  Staged controls (rollout is "staged" in the standard) can stop mail, sign-ins or sharing that people rely
  on. Run the matching query first, tell users, and apply them one ring at a time with -Controls.

  With -Apply the script first reads the current value of each setting and writes it to an undo file. If the
  value cannot be read or saved, that setting is not changed. -Undo <file> puts the old values back, newest
  change first, and also only prints them until you add -Apply. The two audit controls (AUD-01, AUD-02) are
  recorded but not undone, because that would switch auditing off. Keep the undo file with the change record:
  it names mailboxes and partner domains, so do not commit it.

  NOT RUN. PowerShell was not available where this folder was built. The cmdlet and parameter names were
  written from the module documentation and were not executed. Run it without -Apply in a lab, read the
  output, then apply in a lab tenant before any real one.

.EXAMPLE
  ./apply-baseline.ps1 -TenantName contoso -Controls EXO-03,SPO-02,SPO-05,AUD-01            # preview only
  ./apply-baseline.ps1 -TenantName contoso -Controls EXO-03,SPO-02,SPO-05,AUD-01 -Apply     # make the change
  ./apply-baseline.ps1 -TenantName contoso -Undo ./baseline-undo-contoso-20261214-090000.json                # preview the old values
  ./apply-baseline.ps1 -TenantName contoso -Undo ./baseline-undo-contoso-20261214-090000.json -Apply         # put them back
#>
[CmdletBinding(DefaultParameterSetName = 'Change')]
param(
    [Parameter(Mandatory)] [string] $TenantName,
    [Parameter(Mandatory, ParameterSetName = 'Change')]
    [Parameter(ParameterSetName = 'Undo')] [string[]] $Controls,       # with -Undo: only these, default all in the file
    [Parameter(ParameterSetName = 'Change')] [string[]] $PartnerDomains,   # needed for SPO-04 and TEAMS-01, skipped when empty
    [Parameter(ParameterSetName = 'Change')] [string] $UndoFolder = '.',   # where the undo file is written
    [Parameter(Mandatory, ParameterSetName = 'Undo')] [string] $Undo,
    [switch] $Apply
)

$ErrorActionPreference = 'Stop'
$restricted = '2af84b1e-32c8-42b7-82bc-daa82404023b'

# Copy the named properties. Stop when one is missing: an undo file without the old value is worse than none.
# Enum values are kept as text so they survive the trip through JSON.
function Read-Props($source, [string[]] $names) {
    $out = @{}
    foreach ($n in $names) {
        if (-not $source -or $source.PSObject.Properties.Name -notcontains $n) { throw "Setting '$n' was not returned, so its current value cannot be saved." }
        $v = $source.$n
        if ($v -is [enum]) { $v = [string]$v }
        elseif ($v -isnot [string] -and $v -is [System.Collections.IEnumerable]) { $v = @($v | ForEach-Object { [string]$_ }) }
        $out[$n] = $v
    }
    return $out
}

$steps = [ordered]@{
    'EXO-01' = @{ Service = 'EXO'; Text = 'Set-HostedOutboundSpamFilterPolicy -Identity Default -AutoForwardingMode Off'
                  Save = { Read-Props (Get-HostedOutboundSpamFilterPolicy -Identity Default) 'AutoForwardingMode' }
                  Undo = { param($o) Set-HostedOutboundSpamFilterPolicy -Identity Default -AutoForwardingMode $o.AutoForwardingMode }
                  Run = { Set-HostedOutboundSpamFilterPolicy -Identity Default -AutoForwardingMode Off } }
    'EXO-02' = @{ Service = 'EXO'; Text = 'Set-TransportConfig -SmtpClientAuthenticationDisabled $true'
                  Save = { Read-Props (Get-TransportConfig) 'SmtpClientAuthenticationDisabled' }
                  Undo = { param($o) Set-TransportConfig -SmtpClientAuthenticationDisabled $o.SmtpClientAuthenticationDisabled }
                  Run = { Set-TransportConfig -SmtpClientAuthenticationDisabled $true } }
    'EXO-03' = @{ Service = 'EXO'; Text = 'Set-OrganizationConfig -OAuth2ClientProfileEnabled $true'
                  Save = { Read-Props (Get-OrganizationConfig) 'OAuth2ClientProfileEnabled' }
                  Undo = { param($o) Set-OrganizationConfig -OAuth2ClientProfileEnabled $o.OAuth2ClientProfileEnabled }
                  Run = { Set-OrganizationConfig -OAuth2ClientProfileEnabled $true } }
    'SPO-01' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -SharingCapability ExternalUserSharingOnly'
                  Save = { Read-Props (Get-SPOTenant) 'SharingCapability' }
                  Undo = { param($o) Set-SPOTenant -SharingCapability $o.SharingCapability }
                  Run = { Set-SPOTenant -SharingCapability ExternalUserSharingOnly } }
    'SPO-02' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -DefaultSharingLinkType Direct'
                  Save = { Read-Props (Get-SPOTenant) 'DefaultSharingLinkType' }
                  Undo = { param($o) Set-SPOTenant -DefaultSharingLinkType $o.DefaultSharingLinkType }
                  Run = { Set-SPOTenant -DefaultSharingLinkType Direct } }
    'SPO-03' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -RequireAnonymousLinksExpireInDays 30'
                  Save = { Read-Props (Get-SPOTenant) 'RequireAnonymousLinksExpireInDays' }
                  Undo = { param($o) Set-SPOTenant -RequireAnonymousLinksExpireInDays ([Math]::Max(0, $o.RequireAnonymousLinksExpireInDays)) }
                  Run = { Set-SPOTenant -RequireAnonymousLinksExpireInDays 30 } }
    'SPO-04' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -SharingDomainRestrictionMode AllowList -SharingAllowedDomainList "<PartnerDomains>"'
                  Needs = 'PartnerDomains'
                  Save = { Read-Props (Get-SPOTenant) 'SharingDomainRestrictionMode', 'SharingAllowedDomainList', 'SharingBlockedDomainList' }
                  Undo = { param($o) $p = @{ SharingDomainRestrictionMode = $o.SharingDomainRestrictionMode }
                            if ($o.SharingDomainRestrictionMode -eq 'AllowList') { $p.SharingAllowedDomainList = $o.SharingAllowedDomainList }
                            if ($o.SharingDomainRestrictionMode -eq 'BlockList') { $p.SharingBlockedDomainList = $o.SharingBlockedDomainList }
                            Set-SPOTenant @p }
                  Run = { Set-SPOTenant -SharingDomainRestrictionMode AllowList -SharingAllowedDomainList ($PartnerDomains -join ' ') } }
    'SPO-05' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -RequireAcceptingAccountMatchInvitedAccount $true'
                  Save = { Read-Props (Get-SPOTenant) 'RequireAcceptingAccountMatchInvitedAccount' }
                  Undo = { param($o) Set-SPOTenant -RequireAcceptingAccountMatchInvitedAccount $o.RequireAcceptingAccountMatchInvitedAccount }
                  Run = { Set-SPOTenant -RequireAcceptingAccountMatchInvitedAccount $true } }
    'SPO-06' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -ExternalUserExpirationRequired $true -ExternalUserExpireInDays 60'
                  Save = { Read-Props (Get-SPOTenant) 'ExternalUserExpirationRequired', 'ExternalUserExpireInDays' }
                  Undo = { param($o) $p = @{ ExternalUserExpirationRequired = $o.ExternalUserExpirationRequired }
                            if ($o.ExternalUserExpirationRequired) { $p.ExternalUserExpireInDays = $o.ExternalUserExpireInDays }
                            Set-SPOTenant @p }
                  Run = { Set-SPOTenant -ExternalUserExpirationRequired $true -ExternalUserExpireInDays 60 } }
    'SPO-07' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -LegacyAuthProtocolsEnabled $false'
                  Save = { Read-Props (Get-SPOTenant) 'LegacyAuthProtocolsEnabled' }
                  Undo = { param($o) Set-SPOTenant -LegacyAuthProtocolsEnabled $o.LegacyAuthProtocolsEnabled }
                  Run = { Set-SPOTenant -LegacyAuthProtocolsEnabled $false } }
    'SPO-08' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -OneDriveSharingCapability ExternalUserSharingOnly'
                  Save = { Read-Props (Get-SPOTenant) 'OneDriveSharingCapability' }
                  Undo = { param($o) Set-SPOTenant -OneDriveSharingCapability $o.OneDriveSharingCapability }
                  Run = { Set-SPOTenant -OneDriveSharingCapability ExternalUserSharingOnly } }
    'SPO-09' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -PreventExternalUsersFromResharing $true'
                  Save = { Read-Props (Get-SPOTenant) 'PreventExternalUsersFromResharing' }
                  Undo = { param($o) Set-SPOTenant -PreventExternalUsersFromResharing $o.PreventExternalUsersFromResharing }
                  Run = { Set-SPOTenant -PreventExternalUsersFromResharing $true } }
    'SPO-10' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -ConditionalAccessPolicy AllowLimitedAccess (needs a Conditional Access policy that uses app enforced restrictions)'
                  Save = { Read-Props (Get-SPOTenant) 'ConditionalAccessPolicy' }
                  Undo = { param($o) Set-SPOTenant -ConditionalAccessPolicy $o.ConditionalAccessPolicy }
                  Run = { Set-SPOTenant -ConditionalAccessPolicy AllowLimitedAccess } }
    'TEAMS-02' = @{ Service = 'Teams'; Text = 'Set-CsTenantFederationConfiguration -AllowTeamsConsumer $false -AllowTeamsConsumerInbound $false'
                  Save = { Read-Props (Get-CsTenantFederationConfiguration) 'AllowTeamsConsumer', 'AllowTeamsConsumerInbound' }
                  Undo = { param($o) Set-CsTenantFederationConfiguration -AllowTeamsConsumer $o.AllowTeamsConsumer -AllowTeamsConsumerInbound $o.AllowTeamsConsumerInbound }
                  Run = { Set-CsTenantFederationConfiguration -AllowTeamsConsumer $false -AllowTeamsConsumerInbound $false } }
    'TEAMS-03' = @{ Service = 'Teams'; Text = 'Set-CsTeamsMeetingPolicy -Identity Global -AllowAnonymousUsersToStartMeeting $false'
                  Save = { Read-Props (Get-CsTeamsMeetingPolicy -Identity Global) 'AllowAnonymousUsersToStartMeeting' }
                  Undo = { param($o) Set-CsTeamsMeetingPolicy -Identity Global -AllowAnonymousUsersToStartMeeting $o.AllowAnonymousUsersToStartMeeting }
                  Run = { Set-CsTeamsMeetingPolicy -Identity Global -AllowAnonymousUsersToStartMeeting $false } }
    'TEAMS-04' = @{ Service = 'Teams'; Text = 'Set-CsTeamsMeetingPolicy -Identity Global -AutoAdmittedUsers EveryoneInCompany'
                  Save = { Read-Props (Get-CsTeamsMeetingPolicy -Identity Global) 'AutoAdmittedUsers' }
                  Undo = { param($o) Set-CsTeamsMeetingPolicy -Identity Global -AutoAdmittedUsers $o.AutoAdmittedUsers }
                  Run = { Set-CsTeamsMeetingPolicy -Identity Global -AutoAdmittedUsers EveryoneInCompany } }
    'TEAMS-05' = @{ Service = 'Teams'; Text = 'Set-CsTeamsClientConfiguration -AllowDropBox $false -AllowBox $false -AllowGoogleDrive $false -AllowShareFile $false -AllowEgnyte $false'
                  Save = { Read-Props (Get-CsTeamsClientConfiguration) 'AllowDropBox', 'AllowBox', 'AllowGoogleDrive', 'AllowShareFile', 'AllowEgnyte' }
                  Undo = { param($o) Set-CsTeamsClientConfiguration -AllowDropBox $o.AllowDropBox -AllowBox $o.AllowBox -AllowGoogleDrive $o.AllowGoogleDrive -AllowShareFile $o.AllowShareFile -AllowEgnyte $o.AllowEgnyte }
                  Run = { Set-CsTeamsClientConfiguration -AllowDropBox $false -AllowBox $false -AllowGoogleDrive $false -AllowShareFile $false -AllowEgnyte $false } }
    'EXT-01' = @{ Service = 'Graph'; Text = 'Update-MgPolicyAuthorizationPolicy -AllowInvitesFrom adminsAndGuestInviters'
                  Save = { Read-Props (Get-MgPolicyAuthorizationPolicy) 'AllowInvitesFrom' }
                  Undo = { param($o) Update-MgPolicyAuthorizationPolicy -AllowInvitesFrom $o.AllowInvitesFrom }
                  Run = { Update-MgPolicyAuthorizationPolicy -AllowInvitesFrom 'adminsAndGuestInviters' } }
    'EXT-02' = @{ Service = 'Graph'; Text = 'Update-MgPolicyAuthorizationPolicy -GuestUserRoleId <restricted role ID>'
                  Save = { Read-Props (Get-MgPolicyAuthorizationPolicy) 'GuestUserRoleId' }
                  Undo = { param($o) Update-MgPolicyAuthorizationPolicy -GuestUserRoleId $o.GuestUserRoleId }
                  Run = { Update-MgPolicyAuthorizationPolicy -GuestUserRoleId $restricted } }
    'DEF-02' = @{ Service = 'Graph'; Text = 'Update-MgPolicyAuthorizationPolicy with ManagePermissionGrantsForSelf.microsoft-user-default-low'
                  Save = { Read-Props (Get-MgPolicyAuthorizationPolicy).DefaultUserRolePermissions 'PermissionGrantPoliciesAssigned' }
                  Undo = { param($o) Update-MgPolicyAuthorizationPolicy -DefaultUserRolePermissions @{ PermissionGrantPoliciesAssigned = @($o.PermissionGrantPoliciesAssigned) } }
                  Run = { Update-MgPolicyAuthorizationPolicy -DefaultUserRolePermissions @{ PermissionGrantPoliciesAssigned = @('ManagePermissionGrantsForSelf.microsoft-user-default-low') } } }
    'AUD-01' = @{ Service = 'EXO'; Text = 'Set-AdminAuditLogConfig -UnifiedAuditLogIngestionEnabled $true'
                  Save = { Read-Props (Get-AdminAuditLogConfig) 'UnifiedAuditLogIngestionEnabled' }
                  Run = { Set-AdminAuditLogConfig -UnifiedAuditLogIngestionEnabled $true } }
    'AUD-02' = @{ Service = 'EXO'; Text = 'Set-MailboxAuditBypassAssociation -AuditBypassEnabled $false for every mailbox that bypasses auditing'
                  Save = { @{ BypassedMailboxes = @(Get-MailboxAuditBypassAssociation -ResultSize Unlimited | Where-Object AuditBypassEnabled | ForEach-Object { [string]$_.Identity }) } }
                  Run = { Get-MailboxAuditBypassAssociation -ResultSize Unlimited | Where-Object AuditBypassEnabled |
                          ForEach-Object { Set-MailboxAuditBypassAssociation -Identity $_.Identity -AuditBypassEnabled $false } } }
}

$connected = @{}
function Connect-Once([string] $service) {
    if ($connected[$service]) { return }
    switch ($service) {
        'EXO'   { Connect-ExchangeOnline -ShowBanner:$false }
        'SPO'   { Connect-SPOService -Url "https://$TenantName-admin.sharepoint.com" }
        'Teams' { Connect-MicrosoftTeams | Out-Null }
        'Graph' { Connect-MgGraph -Scopes 'Policy.ReadWrite.Authorization' -NoWelcome }
    }
    $connected[$service] = $true
}

if ($Undo) {
    $saved = Get-Content -Raw -Path $Undo | ConvertFrom-Json
    if ($saved.tenant -ne $TenantName) { throw "The undo file belongs to tenant '$($saved.tenant)', not '$TenantName'." }
    $entries = @($saved.entries)
    if ($Controls) {
        foreach ($id in $Controls) { if ($entries.id -notcontains $id) { throw "$id is not in the undo file." } }
        $entries = @($entries | Where-Object { $Controls -contains $_.id })
    }
    [array]::Reverse($entries)
    foreach ($e in $entries) {
        $step = $steps[$e.id]
        $old = $e.values | ConvertTo-Json -Compress
        if (-not $step) { throw "$($e.id) in the undo file is not known to this script." }
        if (-not $step.Undo) { Write-Warning "$($e.id) is not undone by this script, it would switch auditing off. Old value: $old"; continue }
        if (-not $Apply) { Write-Host "WOULD RESTORE  $($e.id)  $old"; continue }
        Connect-Once $step.Service
        Write-Host "RESTORING  $($e.id)  $old"
        & $step.Undo $e.values
    }
    if (-not $Apply) { Write-Host 'Preview only. Add -Apply to put the old values back.' }
    return
}

$undoFile = Join-Path $UndoFolder ('baseline-undo-{0}-{1:yyyyMMdd-HHmmss}.json' -f $TenantName, (Get-Date))
$undoLog = @{ tenant = $TenantName; entries = @() }

foreach ($id in $Controls) {
    $step = $steps[$id]
    if (-not $step) { Write-Warning "$id is not scripted here. See runbooks/03-roll-out-by-ring.md."; continue }
    if ($step.Needs -and -not (Get-Variable $step.Needs -ValueOnly -ErrorAction SilentlyContinue)) {
        Write-Warning "$id needs -$($step.Needs). Skipped."; continue
    }
    if (-not $Apply) { Write-Host "WOULD RUN  $id  $($step.Text)"; continue }
    Connect-Once $step.Service
    $undoLog.entries += @{ id = $id; savedAt = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'); values = (& $step.Save) }
    $undoLog | ConvertTo-Json -Depth 6 | Set-Content -Path $undoFile -Encoding utf8
    Write-Host "RUNNING    $id  $($step.Text)"
    & $step.Run
}
if (-not $Apply) { Write-Host 'Preview only. Add -Apply to make the changes.' }
elseif ($undoLog.entries) { Write-Host "Old values saved in $undoFile. To go back: -Undo '$undoFile'" }
