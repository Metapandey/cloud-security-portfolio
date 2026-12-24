<#
.SYNOPSIS
  Read-only collector. Writes the settings export that check_baseline.py reads.

.DESCRIPTION
  Connects to Exchange Online, SharePoint Online, Microsoft Teams, Microsoft Graph and Security & Compliance
  PowerShell with read access and changes nothing. The output has the same shape as data/m365-settings.sample.json: tenant, exchange,
  sharepoint, teams, entra and audit.

  Things Graph and the admin modules cannot tell you are passed in as parameters, and a setting you do not
  pass is left out of the export, so the checker reports it as NOT CHECKED instead of guessing.

  NOT RUN. PowerShell was not available where this folder was built, so this script was written from the
  module documentation and never executed. Run it in a lab tenant first, compare the output with the
  sample file and fix any property name that differs. Things to confirm: the DMARC lookup (it needs
  Resolve-DnsName and public DNS), the Teams federation allow list property, the Teams cloud storage
  properties, and the value that Get-SPOTenant returns for ConditionalAccessPolicy.

.EXAMPLE
  ./export-settings.ps1 -TenantName contoso -AuditRetentionDays 180 -SignInLogsToWorkspace -OutFile m365-settings.json
#>
param(
    [Parameter(Mandatory)] [string] $TenantName,          # the part before .onmicrosoft.com
    [int] $AuditRetentionDays,                             # leave out if unknown
    [switch] $SignInLogsToWorkspace,                       # say yes only if a diagnostic setting exists
    [string] $OutFile = 'm365-settings.json'
)

$ErrorActionPreference = 'Stop'
Connect-ExchangeOnline -ShowBanner:$false
Connect-SPOService -Url "https://$TenantName-admin.sharepoint.com"
Connect-MicrosoftTeams | Out-Null
Connect-MgGraph -Scopes 'Policy.Read.All', 'Directory.Read.All' -NoWelcome
$ctx = Get-MgContext

# Exchange Online
$org = Get-OrganizationConfig
$transport = Get-TransportConfig
$outbound = Get-HostedOutboundSpamFilterPolicy -Identity Default
$domains = @(Get-AcceptedDomain | Where-Object { $_.DomainName -notlike '*.onmicrosoft.com' })
$dkim = @{}; Get-DkimSigningConfig | ForEach-Object { $dkim[$_.Domain] = [bool]$_.Enabled }
$domainRows = foreach ($d in $domains) {
    $name = $d.DomainName
    $txt = try { (Resolve-DnsName "_dmarc.$name" -Type TXT -ErrorAction Stop | Where-Object Strings -match 'v=DMARC1').Strings -join '' } catch { '' }
    $policy = if ($txt -match 'p=(none|quarantine|reject)') { $Matches[1] } else { 'missing' }
    [ordered]@{ name = $name; dkimEnabled = [bool]$dkim[$name]; dmarcPolicy = $policy }
}
$rules = @(Get-TransportRule | Where-Object { $_.State -eq 'Enabled' -and ($_.SetSCL -eq -1 -or $_.RedirectMessageTo -or $_.BlindCopyTo) })
$preset = 'None'
if ((Get-EOPProtectionPolicyRule -ErrorAction SilentlyContinue | Where-Object { $_.Identity -like 'Strict*' -and $_.State -eq 'Enabled' })) { $preset = 'Strict' }
elseif ((Get-EOPProtectionPolicyRule -ErrorAction SilentlyContinue | Where-Object { $_.Identity -like 'Standard*' -and $_.State -eq 'Enabled' })) { $preset = 'Standard' }
$cas = @(Get-CASMailbox -ResultSize Unlimited)
$legacy = @($cas | Where-Object { $_.PopEnabled -or $_.ImapEnabled }).Count
$exchange = [ordered]@{
    autoForwardingMode          = [string]$outbound.AutoForwardingMode
    smtpClientAuthDisabled      = [bool]$transport.SmtpClientAuthenticationDisabled
    oauth2ClientProfileEnabled  = [bool]$org.OAuth2ClientProfileEnabled
    domains                     = @($domainRows)
    domainsWithoutDkim          = @($domainRows | Where-Object { -not $_.dkimEnabled } | ForEach-Object { $_.name })
    domainsBelowDmarcQuarantine = @($domainRows | Where-Object { $_.dmarcPolicy -notin 'quarantine', 'reject' } | ForEach-Object { $_.name })
    riskyTransportRules         = @($rules | ForEach-Object { $_.Name })
    presetSecurityPolicy        = $preset
    mailboxCount                = $cas.Count
    popImapMailboxPercent       = if ($cas.Count) { [math]::Round(100.0 * $legacy / $cas.Count, 1) } else { 0 }
}

# SharePoint and OneDrive
$spo = Get-SPOTenant
$sharepoint = [ordered]@{
    sharingCapability            = [string]$spo.SharingCapability
    oneDriveSharingCapability    = [string]$spo.OneDriveSharingCapability
    defaultSharingLinkType       = [string]$spo.DefaultSharingLinkType
    anyoneLinkExpiryDays         = if ($spo.RequireAnonymousLinksExpireInDays -gt 0) { [int]$spo.RequireAnonymousLinksExpireInDays } else { $null }
    domainRestrictionMode        = [string]$spo.SharingDomainRestrictionMode
    requireAcceptingAccountMatch = [bool]$spo.RequireAcceptingAccountMatchInvitedAccount
    guestExpiryDays              = if ($spo.ExternalUserExpirationRequired) { [int]$spo.ExternalUserExpireInDays } else { $null }
    legacyAuthProtocolsEnabled   = [bool]$spo.LegacyAuthProtocolsEnabled
    preventExternalResharing     = [bool]$spo.PreventExternalUsersFromResharing
    unmanagedDeviceControl       = [string]$spo.ConditionalAccessPolicy
}

# Teams
$fed = Get-CsTenantFederationConfiguration
$meet = Get-CsTeamsMeetingPolicy -Identity Global
$client = Get-CsTeamsClientConfiguration
$mode = if (-not $fed.AllowFederatedUsers) { 'Blocked' } elseif ($fed.AllowedDomains -and "$($fed.AllowedDomains)" -notmatch 'AllowAllKnownDomains') { 'AllowList' } else { 'AllowAllKnownDomains' }
$storage = @()
foreach ($p in 'AllowDropBox', 'AllowBox', 'AllowGoogleDrive', 'AllowShareFile', 'AllowEgnyte') { if ($client.$p) { $storage += $p.Substring(5) } }
$teams = [ordered]@{
    federationMode            = $mode
    consumerAccessAllowed     = [bool]($fed.AllowTeamsConsumer -or $fed.AllowTeamsConsumerInbound)
    anonymousCanStartMeeting  = [bool]$meet.AllowAnonymousUsersToStartMeeting
    autoAdmittedUsers         = [string]$meet.AutoAdmittedUsers
    thirdPartyStorageEnabled  = @($storage)
}

# Microsoft Entra ID, through Graph
$authz = Invoke-MgGraphRequest -Method GET -Uri '/v1.0/policies/authorizationPolicy'
$sd = Invoke-MgGraphRequest -Method GET -Uri '/v1.0/policies/identitySecurityDefaultsEnforcementPolicy'
$acr = Invoke-MgGraphRequest -Method GET -Uri '/v1.0/policies/adminConsentRequestPolicy'
$grants = @($authz.defaultUserRolePermissions.permissionGrantPoliciesAssigned)
$consent = if ($grants.Count -eq 0) { 'none' } elseif ($grants -match 'microsoft-user-default-legacy') { 'all' } elseif ($grants -match 'microsoft-user-default-low') { 'verifiedLowRisk' } else { 'custom' }
$guestRole = switch ($authz.guestUserRoleId) {
    'a0b1b346-4d3e-4e8b-98f8-753987be4970' { 'sameAsMember' }
    '10dae51f-b6af-4016-8d66-8c2a99b929b3' { 'limited' }
    '2af84b1e-32c8-42b7-82bc-daa82404023b' { 'restricted' }
    default { 'unknown' }
}
$ca = (Invoke-MgGraphRequest -Method GET -Uri '/v1.0/identity/conditionalAccess/policies').value
$caMfa = [bool]($ca | Where-Object {
    $_.state -eq 'enabled' -and $_.conditions.users.includeUsers -contains 'All' -and
    $_.conditions.applications.includeApplications -contains 'All' -and $_.grantControls.builtInControls -contains 'mfa' -and
    -not $_.conditions.signInRiskLevels -and -not $_.conditions.userRiskLevels })
$groupSetting = (Invoke-MgGraphRequest -Method GET -Uri '/v1.0/groupSettings').value | Where-Object displayName -eq 'Group.Unified'
$creation = ($groupSetting.values | Where-Object name -eq 'EnableGroupCreation').value
$allowedGroup = ($groupSetting.values | Where-Object name -eq 'GroupCreationAllowedGroupId').value
$entra = [ordered]@{
    securityDefaultsEnabled     = [bool]$sd.isEnabled
    caMfaPolicyEnabled          = $caMfa
    allowInvitesFrom            = [string]$authz.allowInvitesFrom
    guestUserAccess             = $guestRole
    groupCreationRestricted     = [bool]($creation -eq 'false' -and $allowedGroup)
    userConsent                 = $consent
    adminConsentWorkflowEnabled = [bool]$acr.isEnabled
}

# Audit and logging
# Read these two before Connect-IPPSSession. Security & Compliance PowerShell has its own
# Get-AdminAuditLogConfig, and there UnifiedAuditLogIngestionEnabled is always False.
$auditCfg = Get-AdminAuditLogConfig
$bypass = @(Get-MailboxAuditBypassAssociation -ResultSize Unlimited | Where-Object AuditBypassEnabled | ForEach-Object { $_.Name })
# Get-ProtectionAlert exists only in Security & Compliance PowerShell.
Connect-IPPSSession -ShowBanner:$false
$alerts = @(Get-ProtectionAlert | Where-Object { -not $_.Disabled } | ForEach-Object { $_.Name })
$audit = [ordered]@{
    unifiedAuditLogEnabled = [bool]$auditCfg.UnifiedAuditLogIngestionEnabled
    auditBypassMailboxes   = $bypass
    alertPolicies          = $alerts
}
if ($PSBoundParameters.ContainsKey('AuditRetentionDays')) { $audit.retentionDays = $AuditRetentionDays }
if ($SignInLogsToWorkspace) { $audit.signInLogsToWorkspace = $true }

[ordered]@{
    tenant     = [ordered]@{ name = $TenantName; id = $ctx.TenantId; collected = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ') }
    exchange   = $exchange
    sharepoint = $sharepoint
    teams      = $teams
    entra      = $entra
    audit      = $audit
} | ConvertTo-Json -Depth 8 | Set-Content -Path $OutFile -Encoding utf8
Write-Host "Wrote $OutFile. It holds real mailbox names when run on a real tenant, so keep it out of repositories."
