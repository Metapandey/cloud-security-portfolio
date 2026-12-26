<#
.SYNOPSIS
  Create the parts of the Copilot rollout standard that have a documented cmdlet. It prints every command and
  runs it only with -Apply.

.DESCRIPTION
  Parts, each one named on purpose:
    -Label         the Restricted PHI label with encryption and no EXTRACT right (LBL-02, LBL-04)
    -CopilotRule   the DLP policy that keeps labelled items out of Copilot, CR-1 (DLP-01)
    -DeviceRule    the Conditional Access policy that asks for a compliant device (DEV-01 to DEV-03)
    -Audit         audit retention for Copilot records (AUD-02)
    -Retention     a retention policy for Copilot interactions (AUD-04)

  A lab run cannot hurt users, for three reasons:
    1. Nothing changes without -Apply.
    2. The DLP policy starts in simulation and the device rule starts in report-only mode. -Enforce turns
       them on. Read the results first.
    3. -DeviceRule refuses to run without the id of the emergency access group.

  The prompt rules CR-2 and CR-3 and the outside mail rule CR-4 are built in the portal (runbook 02). The
  cmdlet help shows an example for labels only, so this script does not guess the other settings.

  Connect first: Connect-IPPSSession for the label, rule, audit and retention parts, and
  Connect-MgGraph -Scopes Policy.ReadWrite.ConditionalAccess,Policy.Read.All for the device rule.

  Written from the cmdlet documentation and not run. Check every parameter in a lab tenant first.

.EXAMPLE
  ./publish-copilot.ps1 -Label -StaffGroup clinical@contoso-lab.example                       # preview
  ./publish-copilot.ps1 -CopilotRule -Apply                                                   # simulation
  ./publish-copilot.ps1 -CopilotRule -Enforce -Apply                                          # after review
  ./publish-copilot.ps1 -DeviceRule -PilotGroupId <id> -BreakGlassGroupId <id> -Apply         # report-only
#>
[CmdletBinding()]
param(
    [string]$Standard = (Join-Path $PSScriptRoot '../config/copilot-hipaa-standard.json'),
    [switch]$Label,
    [string]$StaffGroup,
    [switch]$CopilotRule,
    [switch]$DeviceRule,
    [string]$PilotGroupId,
    [string]$BreakGlassGroupId,
    [switch]$Audit,
    [switch]$Retention,
    [switch]$Enforce,
    [switch]$Apply
)

$ErrorActionPreference = 'Stop'
$std = Get-Content -Raw -Path $Standard | ConvertFrom-Json

function Invoke-Step {
    param([string]$Cmdlet, [hashtable]$Params)
    $shown = ($Params.Keys | Sort-Object | ForEach-Object { "-$_ $($Params[$_] | ConvertTo-Json -Compress -Depth 20)" }) -join ' '
    if ($Apply) {
        Write-Host "APPLY   $Cmdlet"
        & $Cmdlet @Params
    } else {
        Write-Host "PREVIEW $Cmdlet $shown"
    }
}

if (-not ($Label -or $CopilotRule -or $DeviceRule -or $Audit -or $Retention)) {
    throw 'Name at least one part: -Label, -CopilotRule, -DeviceRule, -Audit or -Retention.'
}

if ($Label) {
    if (-not $StaffGroup) { throw '-Label needs -StaffGroup, the mail address of the group that may open PHI.' }
    $rights = @($std.label.staffRights)
    foreach ($r in $std.label.forbiddenRights) {
        if ($rights -contains $r) { throw "The standard gives $r to staff. Remove it, or Copilot can read PHI files." }
    }
    Invoke-Step 'New-Label' @{
        Name                        = $std.label.name
        DisplayName                 = $std.label.displayName
        Tooltip                     = 'Patient information. Encrypted, and not used by Copilot.'
        EncryptionEnabled           = $true
        EncryptionProtectionType    = 'Template'
        EncryptionRightsDefinitions = "${StaffGroup}:$($rights -join ',')"
    }
    Write-Host 'Next: publish the label to the ring groups in a label policy, then test it with two users.'
}

if ($CopilotRule) {
    $rule = $std.copilotRules | Where-Object { $_.id -eq 'CR-1' }
    $labelId = '<label id>'
    if ($Apply) { $labelId = (Get-Label -Identity $rule.label).Guid.ToString() }
    $mode = if ($Enforce) { 'Enable' } else { 'TestWithoutNotifications' }
    $policy = 'Contoso-Copilot-Restricted-PHI'
    # The location id is the Microsoft 365 Copilot location from the New-DlpCompliancePolicy help.
    $location = '[{"Workload":"Applications","Location":"470f2276-e011-4e9d-a6ec-20768be3a4b0","Inclusions":[{"Type":"Tenant","Identity":"All"}]}]'
    $exists = $Apply -and (Get-DlpCompliancePolicy -Identity $policy -ErrorAction SilentlyContinue)
    if ($exists) {
        Invoke-Step 'Set-DlpCompliancePolicy' @{ Identity = $policy; Mode = $mode }
    } else {
        Invoke-Step 'New-DlpCompliancePolicy' @{ Name = $policy; Mode = $mode; Locations = $location; EnforcementPlanes = @('CopilotExperiences') }
        $advanced = @{
            Version   = '1.0'
            Condition = @{
                Operator      = 'And'
                SubConditions = @(@{
                        ConditionName = 'ContentContainsSensitiveInformation'
                        Value         = @(@{ groups = @(@{ Operator = 'Or'; name = 'Default'; labels = @(@{ name = $labelId; type = 'Sensitivity' }) }) })
                    })
            }
        } | ConvertTo-Json -Depth 100
        Invoke-Step 'New-DlpComplianceRule' @{
            Name = $rule.name; Policy = $policy; AdvancedRule = $advanced
            RestrictAccess = @(@{ setting = 'ExcludeContentProcessing'; value = 'Block' })
        }
    }
}

if ($DeviceRule) {
    if (-not $BreakGlassGroupId) { throw '-DeviceRule needs -BreakGlassGroupId. DEV-03 is Critical.' }
    if (-not $PilotGroupId) { throw '-DeviceRule needs -PilotGroupId, the group of the current ring.' }
    $state = if ($Enforce) { 'enabled' } else { 'enabledForReportingButNotEnforced' }
    $name = 'Contoso-CA-Copilot-Compliant-Device'
    $found = if ($Apply) { Get-MgIdentityConditionalAccessPolicy -Filter "displayName eq '$name'" }
    if ($found) {
        Invoke-Step 'Update-MgIdentityConditionalAccessPolicy' @{ ConditionalAccessPolicyId = $found.Id; BodyParameter = @{ state = $state } }
    } else {
        Invoke-Step 'New-MgIdentityConditionalAccessPolicy' @{
            BodyParameter = @{
                displayName   = $name
                state         = $state
                conditions    = @{
                    # Copilot is reached through the Microsoft 365 apps, so the rule covers the Office 365 group.
                    applications   = @{ includeApplications = @('Office365') }
                    users          = @{ includeGroups = @($PilotGroupId); excludeGroups = @($BreakGlassGroupId) }
                    clientAppTypes = @('all')
                }
                grantControls = @{ operator = 'OR'; builtInControls = @('compliantDevice') }
            }
        }
    }
}

if ($Audit) {
    Invoke-Step 'New-UnifiedAuditLogRetentionPolicy' @{
        Name = 'Contoso-Copilot-Audit-7-Years'; RecordTypes = 'CopilotInteraction'; RetentionDuration = 'SevenYears'; Priority = 100
    }
}

if ($Retention) {
    $policy = 'Contoso-Retention-Copilot'
    Invoke-Step 'New-AppRetentionCompliancePolicy' @{ Name = $policy; Applications = 'User:M365Copilot'; ExchangeLocation = 'All' }
    Invoke-Step 'New-AppRetentionComplianceRule' @{ Name = "$policy-Rule"; Policy = $policy; RetentionDuration = 2555; RetentionComplianceAction = 'Keep' }
}
