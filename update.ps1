[CmdletBinding()]
param(
    [string]$UserHome, [string]$CodexHome, [switch]$Apply, [switch]$DryRun, [switch]$Rollback
)

& (Join-Path $PSScriptRoot 'scripts\invoke-install.ps1') update @PSBoundParameters
exit $LASTEXITCODE
