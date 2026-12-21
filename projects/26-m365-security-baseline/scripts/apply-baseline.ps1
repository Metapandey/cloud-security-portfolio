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

  NOT RUN. PowerShell was not available where this folder was built. The cmdlet and parameter names were
  written from the module documentation and were not executed. Run it without -Apply in a lab, read the
  output, then apply in a lab tenant before any real one.

.EXAMPLE
  ./apply-baseline.ps1 -TenantName contoso -Controls EXO-03,SPO-02,SPO-05,AUD-01            # preview only
  ./apply-baseline.ps1 -TenantName contoso -Controls EXO-03,SPO-02,SPO-05,AUD-01 -Apply     # make the change
#>
param(
    [Parameter(Mandatory)] [string] $TenantName,
    [Parameter(Mandatory)] [string[]] $Controls,
    [string[]] $PartnerDomains,        # needed for SPO-04 and TEAMS-01, skipped when empty
    [switch] $Apply
)

$ErrorActionPreference = 'Stop'
$restricted = '2af84b1e-32c8-42b7-82bc-daa82404023b'
$steps = [ordered]@{
    'EXO-01' = @{ Service = 'EXO'; Text = 'Set-HostedOutboundSpamFilterPolicy -Identity Default -AutoForwardingMode Off'
                  Run = { Set-HostedOutboundSpamFilterPolicy -Identity Default -AutoForwardingMode Off } }
    'EXO-02' = @{ Service = 'EXO'; Text = 'Set-TransportConfig -SmtpClientAuthenticationDisabled $true'
                  Run = { Set-TransportConfig -SmtpClientAuthenticationDisabled $true } }
    'EXO-03' = @{ Service = 'EXO'; Text = 'Set-OrganizationConfig -OAuth2ClientProfileEnabled $true'
                  Run = { Set-OrganizationConfig -OAuth2ClientProfileEnabled $true } }
    'SPO-01' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -SharingCapability ExternalUserSharingOnly'
                  Run = { Set-SPOTenant -SharingCapability ExternalUserSharingOnly } }
    'SPO-02' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -DefaultSharingLinkType Direct'
                  Run = { Set-SPOTenant -DefaultSharingLinkType Direct } }
    'SPO-03' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -RequireAnonymousLinksExpireInDays 30'
                  Run = { Set-SPOTenant -RequireAnonymousLinksExpireInDays 30 } }
    'SPO-04' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -SharingDomainRestrictionMode AllowList -SharingAllowedDomainList "<PartnerDomains>"'
                  Needs = 'PartnerDomains'
                  Run = { Set-SPOTenant -SharingDomainRestrictionMode AllowList -SharingAllowedDomainList ($PartnerDomains -join ' ') } }
    'SPO-05' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -RequireAcceptingAccountMatchInvitedAccount $true'
                  Run = { Set-SPOTenant -RequireAcceptingAccountMatchInvitedAccount $true } }
    'SPO-06' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -ExternalUserExpirationRequired $true -ExternalUserExpireInDays 60'
                  Run = { Set-SPOTenant -ExternalUserExpirationRequired $true -ExternalUserExpireInDays 60 } }
    'SPO-07' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -LegacyAuthProtocolsEnabled $false'
                  Run = { Set-SPOTenant -LegacyAuthProtocolsEnabled $false } }
    'SPO-08' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -OneDriveSharingCapability ExternalUserSharingOnly'
                  Run = { Set-SPOTenant -OneDriveSharingCapability ExternalUserSharingOnly } }
    'SPO-09' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -PreventExternalUsersFromResharing $true'
                  Run = { Set-SPOTenant -PreventExternalUsersFromResharing $true } }
    'SPO-10' = @{ Service = 'SPO'; Text = 'Set-SPOTenant -ConditionalAccessPolicy AllowLimitedAccess (needs a Conditional Access policy that uses app enforced restrictions)'
                  Run = { Set-SPOTenant -ConditionalAccessPolicy AllowLimitedAccess } }
    'TEAMS-02' = @{ Service = 'Teams'; Text = 'Set-CsTenantFederationConfiguration -AllowTeamsConsumer $false -AllowTeamsConsumerInbound $false'
                  Run = { Set-CsTenantFederationConfiguration -AllowTeamsConsumer $false -AllowTeamsConsumerInbound $false } }
    'TEAMS-03' = @{ Service = 'Teams'; Text = 'Set-CsTeamsMeetingPolicy -Identity Global -AllowAnonymousUsersToStartMeeting $false'
                  Run = { Set-CsTeamsMeetingPolicy -Identity Global -AllowAnonymousUsersToStartMeeting $false } }
    'TEAMS-04' = @{ Service = 'Teams'; Text = 'Set-CsTeamsMeetingPolicy -Identity Global -AutoAdmittedUsers EveryoneInCompany'
                  Run = { Set-CsTeamsMeetingPolicy -Identity Global -AutoAdmittedUsers EveryoneInCompany } }
    'TEAMS-05' = @{ Service = 'Teams'; Text = 'Set-CsTeamsClientConfiguration -AllowDropBox $false -AllowBox $false -AllowGoogleDrive $false -AllowShareFile $false -AllowEgnyte $false'
                  Run = { Set-CsTeamsClientConfiguration -AllowDropBox $false -AllowBox $false -AllowGoogleDrive $false -AllowShareFile $false -AllowEgnyte $false } }
    'EXT-01' = @{ Service = 'Graph'; Text = 'Update-MgPolicyAuthorizationPolicy -AllowInvitesFrom adminsAndGuestInviters'
                  Run = { Update-MgPolicyAuthorizationPolicy -AllowInvitesFrom 'adminsAndGuestInviters' } }
    'EXT-02' = @{ Service = 'Graph'; Text = 'Update-MgPolicyAuthorizationPolicy -GuestUserRoleId <restricted role ID>'
                  Run = { Update-MgPolicyAuthorizationPolicy -GuestUserRoleId $restricted } }
    'DEF-02' = @{ Service = 'Graph'; Text = 'Update-MgPolicyAuthorizationPolicy with ManagePermissionGrantsForSelf.microsoft-user-default-low'
                  Run = { Update-MgPolicyAuthorizationPolicy -DefaultUserRolePermissions @{ PermissionGrantPoliciesAssigned = @('ManagePermissionGrantsForSelf.microsoft-user-default-low') } } }
    'AUD-01' = @{ Service = 'EXO'; Text = 'Set-AdminAuditLogConfig -UnifiedAuditLogIngestionEnabled $true'
                  Run = { Set-AdminAuditLogConfig -UnifiedAuditLogIngestionEnabled $true } }
    'AUD-02' = @{ Service = 'EXO'; Text = 'Set-MailboxAuditBypassAssociation -AuditBypassEnabled $false for every mailbox that bypasses auditing'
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

foreach ($id in $Controls) {
    $step = $steps[$id]
    if (-not $step) { Write-Warning "$id is not scripted here. See runbooks/03-roll-out-by-ring.md."; continue }
    if ($step.Needs -and -not (Get-Variable $step.Needs -ValueOnly -ErrorAction SilentlyContinue)) {
        Write-Warning "$id needs -$($step.Needs). Skipped."; continue
    }
    if (-not $Apply) { Write-Host "WOULD RUN  $id  $($step.Text)"; continue }
    Connect-Once $step.Service
    Write-Host "RUNNING    $id  $($step.Text)"
    & $step.Run
}
if (-not $Apply) { Write-Host 'Preview only. Add -Apply to make the changes.' }
