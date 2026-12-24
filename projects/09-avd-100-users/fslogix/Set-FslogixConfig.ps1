<#
.SYNOPSIS
  Write the FSLogix profile container settings on a session host image.
.DESCRIPTION
  Run once while building the image, or push the same values with an Intune settings policy.
  Requires an elevated session on the host. Not run in the environment that wrote it.
  PreventLoginWithFailure and PreventLoginWithTempProfile stop a user from working in a profile that will be
  lost. They also block every sign-in when the share is not reachable, so test the share first.
.EXAMPLE
  ./Set-FslogixConfig.ps1 -ProfileShare '\\contosoavdfsl.file.core.windows.net\profiles' -RedirectionsFolder 'C:\ProgramData\FSLogix'
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)] [string] $ProfileShare,
    [int] $SizeInMBs = 10240,
    # Folder on the image that holds redirections.xml. Leave empty to run without redirections.
    [string] $RedirectionsFolder
)

$ErrorActionPreference = 'Stop'
$key = 'HKLM:\SOFTWARE\FSLogix\Profiles'
$values = @{
    Enabled                       = 1
    VHDLocations                  = $ProfileShare
    SizeInMBs                     = $SizeInMBs
    IsDynamic                     = 1
    VolumeType                    = 'VHDX'
    FlipFlopProfileDirectoryName  = 1
    DeleteLocalProfileWhenVHDShouldApply = 1
    PreventLoginWithFailure       = 1
    PreventLoginWithTempProfile   = 1
    LockedRetryCount              = 3
    LockedRetryInterval           = 15
}

if ($RedirectionsFolder) {
    if (-not (Test-Path (Join-Path $RedirectionsFolder 'redirections.xml'))) { throw "redirections.xml not found in $RedirectionsFolder" }
    $values.RedirXMLSourceFolder = $RedirectionsFolder
}

if (-not (Test-Path $key)) {
    if ($PSCmdlet.ShouldProcess($key, 'Create key')) { New-Item -Path $key -Force | Out-Null }
}
foreach ($name in $values.Keys) {
    $v = $values[$name]
    $type = if ($v -is [int]) { 'DWord' } else { 'String' }
    if ($PSCmdlet.ShouldProcess("$key\$name", "Set to $v")) {
        New-ItemProperty -Path $key -Name $name -Value $v -PropertyType $type -Force | Out-Null
    }
}

# Cloud Kerberos ticket retrieval, needed when Azure Files uses Entra Kerberos. Takes effect after a restart.
$kerb = 'HKLM:\SYSTEM\CurrentControlSet\Control\Lsa\Kerberos\Parameters'
if ($PSCmdlet.ShouldProcess($kerb, 'Enable cloud Kerberos ticket retrieval')) {
    if (-not (Test-Path $kerb)) { New-Item -Path $kerb -Force | Out-Null }
    New-ItemProperty -Path $kerb -Name CloudKerberosTicketRetrievalEnabled -Value 1 -PropertyType DWord -Force | Out-Null
}

# Load credential keys from the roaming profile, so sign-in works on any host in the pool
$cred = 'HKLM:\SOFTWARE\Policies\Microsoft\AzureADAccount'
if ($PSCmdlet.ShouldProcess($cred, 'Load credential keys from the profile')) {
    if (-not (Test-Path $cred)) { New-Item -Path $cred -Force | Out-Null }
    New-ItemProperty -Path $cred -Name LoadCredKeyFromProfile -Value 1 -PropertyType DWord -Force | Out-Null
}
Write-Output 'FSLogix profile settings written. Restart the host, sign in as a test user and check the VHDX appears on the share.'
