<#
.SYNOPSIS
  Write the FSLogix profile container settings on a session host image.
.DESCRIPTION
  Run once while building the image, or push the same values with an Intune settings policy.
  Requires an elevated session on the host. Not run in the environment that wrote it.
.EXAMPLE
  ./Set-FslogixConfig.ps1 -ProfileShare '\\contosoavdfsl.file.core.windows.net\profiles'
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)] [string] $ProfileShare,
    [int] $SizeInMBs = 30000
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

# Cloud Kerberos ticket retrieval, needed when Azure Files uses Entra Kerberos
$kerb = 'HKLM:\Software\Policies\Microsoft\AzureADAccount'
if ($PSCmdlet.ShouldProcess($kerb, 'Enable cloud Kerberos ticket retrieval')) {
    if (-not (Test-Path $kerb)) { New-Item -Path $kerb -Force | Out-Null }
    New-ItemProperty -Path $kerb -Name LoadCredKeyFromProfile -Value 1 -PropertyType DWord -Force | Out-Null
}
Write-Output 'FSLogix profile settings written. Sign in as a test user and check the VHDX appears on the share.'
