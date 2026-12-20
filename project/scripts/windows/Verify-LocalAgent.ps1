#Requires -Version 7.0
param(
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_-]*$')]
    [string]$RunId = "rivora-$([DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss'))",
    [switch]$DesktopSmoke,
    [ValidateSet('Baseline','Unit','Integration','Desktop','All')][string]$Suite = 'All',
    [switch]$BuildInstaller,
    [switch]$Resume
)
$ErrorActionPreference = 'Stop'
if ($Suite -eq 'Baseline') { $Suite = 'Unit' }
if ($DesktopSmoke) { $Suite = 'Desktop' }
& (Join-Path $PSScriptRoot 'Invoke-DirectAgentVerification.ps1') -RunId $RunId -Suite $Suite -Resume:$Resume -BuildInstaller:$BuildInstaller
exit $LASTEXITCODE
