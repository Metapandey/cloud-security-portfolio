<#
.SYNOPSIS
  Parse and analyse every PowerShell script in the repository.
.DESCRIPTION
  A syntax error or an analyser finding of severity Error fails the check. Warnings are listed and do not.
  Nothing is run: the scripts need a tenant or a domain.
#>
$ErrorActionPreference = 'Stop'
if (-not (Get-Module -ListAvailable PSScriptAnalyzer)) {
  Install-Module PSScriptAnalyzer -Scope CurrentUser -Force
}
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$files = @(Get-ChildItem -Path (Join-Path $root 'projects') -Recurse -Filter *.ps1)
if (-not $files) { throw 'No PowerShell scripts found.' }

$errorCount = 0
$warnings = @()
foreach ($file in $files) {
  $name = $file.FullName.Substring($root.Length + 1).Replace('\', '/')
  $syntax = $null
  [void][System.Management.Automation.Language.Parser]::ParseFile($file.FullName, [ref]$null, [ref]$syntax)
  foreach ($e in $syntax) {
    $errorCount++
    Write-Host "::error file=$name,line=$($e.Extent.StartLineNumber),title=PowerShell syntax::$($e.Message)"
  }
  foreach ($f in @(Invoke-ScriptAnalyzer -Path $file.FullName -Severity Error, Warning)) {
    if ("$($f.Severity)" -eq 'Error') {
      $errorCount++
      Write-Host "::error file=$name,line=$($f.Line),title=$($f.RuleName)::$($f.Message)"
    } else {
      $warnings += "${name}:$($f.Line) $($f.RuleName)"
    }
  }
}
Write-Host "$($files.Count) scripts, $errorCount errors, $($warnings.Count) warnings"
$warnings | Group-Object { ($_ -split ' ')[1] } | Sort-Object Count -Descending | ForEach-Object { Write-Host "  $($_.Count) $($_.Name)" }
if ($errorCount) { exit 1 }
