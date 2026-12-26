<#
.SYNOPSIS
  Read-only collector. Writes the tenant export that assess.py scores.

.DESCRIPTION
  Uses the Microsoft Graph PowerShell SDK with read scopes only. It changes nothing in the tenant.
  The output has the same shape as data/tenant-export.sample.json: breakGlass, monitoring, users,
  conditionalAccess, roles, accessReviews and externalCollaboration.

  NOT RUN. PowerShell was not available where this folder was built, so this script was written
  against the Graph documentation and never executed. Run it in a lab tenant first, compare the
  output with the sample file, and fix property names that differ. Things to confirm: the
  registration report method names, the role policy rule IDs, the access review recurrence
  pattern, and that Graph exposes no "report-only since" date (the modified date is used).

.EXAMPLE
  ./collect-export.ps1 -BreakGlassUpn breakglass01@contoso.example,breakglass02@contoso.example `
      -BreakGlassAlertExists -DomainRestrictionMode none -OutFile export.json
#>
param(
    [Parameter(Mandatory)] [string[]] $BreakGlassUpn,
    [switch] $BreakGlassAlertExists,
    [ValidateSet('none', 'allowlist', 'denylist')] [string] $DomainRestrictionMode,
    [string] $OutFile = 'tenant-export.json'
)

$ErrorActionPreference = 'Stop'
$scopes = 'Policy.Read.All', 'Directory.Read.All', 'RoleManagement.Read.Directory', 'AuditLog.Read.All',
          'AccessReview.Read.All', 'User.Read.All', 'RoleManagementPolicy.Read.Directory'
Connect-MgGraph -Scopes $scopes -NoWelcome
$now = (Get-Date).ToUniversalTime()
$ctx = Get-MgContext

function Get-Raw([string] $uri) { Invoke-MgGraphRequest -Method GET -Uri $uri }
function Get-All([string] $uri) {
    $items = @()
    while ($uri) { $page = Get-Raw $uri; $items += $page.value; $uri = $page.'@odata.nextLink' }
    $items
}
function Iso($d) { if ($d) { ([datetime]$d).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ') } else { $null } }

# Registration report: one row per user, with the methods they have registered.
$methodMap = @{
    fido2SecurityKey = 'fido2'; windowsHelloForBusiness = 'windowsHello'; microsoftAuthenticatorPush = 'authenticatorApp'
    softwareOneTimePasscode = 'authenticatorApp'; mobilePhone = 'sms'; alternateMobilePhone = 'voice'; officePhone = 'voice'
}
$reg = @{}
foreach ($r in (Get-All '/v1.0/reports/authenticationMethods/userRegistrationDetails')) {
    $methods = @($r.methodsRegistered | ForEach-Object {
        if ($methodMap.ContainsKey($_)) { $methodMap[$_] } elseif ($_ -match 'certificate') { 'certificate' }
    } | Select-Object -Unique)
    $reg[$r.userPrincipalName.ToLower()] = @{ registered = [bool]$r.isMfaRegistered; methods = $methods }
}

# Users, with last sign-in (needs Entra ID P1) and, for guests, the sponsor.
$roleAssignments = @()
$users = @()
foreach ($u in (Get-All '/v1.0/users?$select=id,userPrincipalName,userType,accountEnabled,signInActivity&$top=999')) {
    $upn = $u.userPrincipalName
    $r = $reg[$upn.ToLower()]
    $sponsor = $null
    if ($u.userType -eq 'Guest') {
        # @() keeps a single sponsor as a list. Without it PowerShell unrolls it and $s[0] is empty.
        $s = @(Get-All "/v1.0/users/$($u.id)/sponsors?`$select=userPrincipalName")
        if ($s.Count -gt 0) { $sponsor = $s[0].userPrincipalName }
    }
    $users += [ordered]@{
        upn = $upn; userType = $u.userType.ToLower(); enabled = [bool]$u.accountEnabled
        dedicatedAdmin = $false   # set by hand or by your naming rule, Graph has no such flag
        mfaRegistered = [bool]($r.registered); methods = @($r.methods | Where-Object { $_ })
        lastSignIn = Iso $u.signInActivity.lastSignInDateTime; sponsor = $sponsor
    }
}

# Conditional Access policies, shaped like the sample file.
$idToUpn = @{}; foreach ($u in (Get-All '/v1.0/users?$select=id,userPrincipalName&$top=999')) { $idToUpn[$u.id] = $u.userPrincipalName }
$policies = foreach ($p in (Get-All '/v1.0/identity/conditionalAccess/policies')) {
    $cu = $p.conditions.users
    $include = @()
    if ($cu.includeUsers -contains 'All') { $include += 'All' }
    if ($cu.includeUsers -contains 'GuestsOrExternalUsers' -or $cu.includeGuestsOrExternalUsers) { $include += 'GuestsOrExternalUsers' }
    if ($cu.includeRoles.Count -gt 0) { $include += 'DirectoryRoles' }
    [ordered]@{
        id = $p.id; name = $p.displayName; state = $p.state; createdDateTime = Iso $p.createdDateTime
        reportOnlySince = if ($p.state -eq 'enabledForReportingButNotEnforced') { Iso $p.modifiedDateTime } else { $null }
        users = [ordered]@{
            include = $include
            excludeUsers = @($cu.excludeUsers | ForEach-Object { if ($idToUpn[$_]) { $idToUpn[$_] } else { $_ } })
            excludeGroups = @($cu.excludeGroups)
        }
        apps = @($p.conditions.applications.includeApplications | ForEach-Object { if ($_ -eq 'All') { 'All' } else { $_ } })
        clientAppTypes = @($p.conditions.clientAppTypes)
        conditions = [ordered]@{ signInRiskLevels = @($p.conditions.signInRiskLevels); userRiskLevels = @($p.conditions.userRiskLevels) }
        grant = [ordered]@{
            operator = $p.grantControls.operator; builtIn = @($p.grantControls.builtInControls)
            authStrength = $p.grantControls.authenticationStrength.displayName
        }
    }
}

# Role assignments with the role name and the principal type. Schedule instances (PIM, Entra ID P2) tell a
# standing assignment from a PIM activation. An activation is skipped, because its eligible assignment is
# already listed. An active assignment with an end date is "timeBound", one without is "permanent".
$roleNames = @{}; foreach ($d in (Get-All '/v1.0/roleManagement/directory/roleDefinitions')) { $roleNames[$d.id] = $d.displayName }
$guestUpns = @($users | Where-Object { $_.userType -eq 'guest' } | ForEach-Object { $_.upn })
function Add-Assignments($uri, $kind) {
    foreach ($a in (Get-All $uri)) {
        if ($a.assignmentType -eq 'Activated') { continue }
        $type = ($a.principal.'@odata.type' -replace '#microsoft.graph.', '')
        $name = if ($a.principal.userPrincipalName) { $a.principal.userPrincipalName } else { $a.principal.displayName }
        [ordered]@{
            role = $roleNames[$a.roleDefinitionId]; principal = $name; principalType = $type
            principalUserType = if ($type -eq 'user') { if ($guestUpns -contains $name) { 'guest' } else { 'member' } } else { $null }
            assignment = if ($kind -eq 'permanent' -and $a.endDateTime) { 'timeBound' } else { $kind }
        }
    }
}
$assignments = @()
$assignments += Add-Assignments '/v1.0/roleManagement/directory/roleAssignmentScheduleInstances?$expand=principal' 'permanent'
$assignments += Add-Assignments '/v1.0/roleManagement/directory/roleEligibilitySchedules?$expand=principal' 'eligible'

# PIM role settings: MFA, justification, approval and maximum window for each directory role.
$pimUri = "/v1.0/policies/roleManagementPolicyAssignments?`$filter=scopeId eq '/' and scopeType eq 'DirectoryRole'&`$expand=policy(`$expand=rules)"
$pim = foreach ($pa in (Get-All $pimUri)) {
    $rules = $pa.policy.rules
    $enable = $rules | Where-Object { $_.id -eq 'Enablement_EndUser_Assignment' }
    $expire = $rules | Where-Object { $_.id -eq 'Expiration_EndUser_Assignment' }
    $approve = $rules | Where-Object { $_.id -eq 'Approval_EndUser_Assignment' }
    $hours = if ($expire.maximumDuration -match 'PT(\d+)H') { [int]$Matches[1] } else { 24 }
    [ordered]@{
        role = $roleNames[$pa.roleDefinitionId]
        requireMfa = [bool]($enable.enabledRules -contains 'MultiFactorAuthentication')
        requireJustification = [bool]($enable.enabledRules -contains 'Justification')
        requireApproval = [bool]$approve.setting.isApprovalRequired
        maxActivationHours = $hours
    }
}

# Access reviews: scope, recurrence in days and overdue instances.
$reviews = foreach ($d in (Get-All '/v1.0/identityGovernance/accessReviews/definitions')) {
    $q = [string]$d.scope.query
    $scope = if ($q -match 'roleManagement|roleAssignment') { 'privilegedRoles' } elseif ($q -match 'guest|Guest') { 'guests' } else { 'groups' }
    $pat = $d.settings.recurrence.pattern
    $days = switch ($pat.type) { 'weekly' { 7 * $pat.interval } 'absoluteMonthly' { 30 * $pat.interval } 'relativeMonthly' { 30 * $pat.interval } default { 9999 } }
    $instances = Get-All "/v1.0/identityGovernance/accessReviews/definitions/$($d.id)/instances"
    $late = @($instances | Where-Object { $_.status -eq 'InProgress' -and [datetime]$_.endDateTime -lt $now }).Count
    [ordered]@{
        name = $d.displayName; scope = $scope; recurrenceDays = $days; status = if ($d.status -eq 'InProgress') { 'active' } else { $d.status.ToLower() }
        autoApply = [bool]$d.settings.autoApplyDecisionsEnabled; overdueInstances = $late
        lastCompleted = Iso (($instances | Where-Object { $_.status -eq 'Completed' } | Sort-Object endDateTime | Select-Object -Last 1).endDateTime)
    }
}

# External collaboration settings.
$auth = Get-Raw '/v1.0/policies/authorizationPolicy'
$inviteMap = @{ everyone = 'everyone'; adminsGuestInvitersAndAllMembers = 'membersAndGuestInviters'; adminsAndGuestInviters = 'adminsAndGuestInviters'; none = 'none' }
$roleMap = @{ '10dae51f-b6af-4016-8d66-8c2a99b929b3' = 'limited'; '2af84b1e-32c8-42b7-82bc-daa82404023b' = 'restricted'; 'a0b1b346-4d3e-4e8b-98f8-753987be4970' = 'sameAsMember' }
$external = [ordered]@{ guestInvitePolicy = $inviteMap[$auth.allowInvitesFrom]; guestUserRole = $roleMap[$auth.guestUserRoleId] }
# The B2B domain allow or deny list has no stable v1.0 endpoint, so it is passed in. Left out, GST-05 is NOT ASSESSED.
if ($DomainRestrictionMode) { $external.domainRestrictionMode = $DomainRestrictionMode; $external.domains = @() }

$export = [ordered]@{
    meta = [ordered]@{ tenantName = $ctx.TenantId; tenantId = $ctx.TenantId; collectedAt = Iso $now; collector = 'collect-export.ps1'; schema = 1 }
    breakGlass = $BreakGlassUpn
    monitoring = [ordered]@{ breakGlassSignInAlert = [bool]$BreakGlassAlertExists }
    users = $users
    conditionalAccess = [ordered]@{ policies = @($policies) }
    roles = [ordered]@{ assignments = $assignments; pimSettings = @($pim) }
    accessReviews = @($reviews)
    externalCollaboration = $external
}
$export | ConvertTo-Json -Depth 10 | Set-Content -Path $OutFile -Encoding utf8
Write-Host "Wrote $OutFile. Treat it as confidential: it holds real user names. Do not commit it."
