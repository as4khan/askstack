[CmdletBinding()]
param(
    [string]$UserHome, [string]$CodexHome, [switch]$Apply, [switch]$DryRun
)

& (Join-Path $PSScriptRoot 'scripts\invoke-install.ps1') install @PSBoundParameters
exit $LASTEXITCODE
