[CmdletBinding()]
param(
    [Parameter(Mandatory, Position = 0)][string]$Action,
    [string]$UserHome, [string]$CodexHome, [switch]$Apply, [switch]$DryRun, [switch]$Rollback
)

$pythonCommand = Get-Command python -CommandType Application -ErrorAction Stop | Select-Object -First 1
$installerArgs = @('-B', (Join-Path $PSScriptRoot 'manage_install.py'), $Action)
# A trailing backslash can escape the native closing quote in Windows PowerShell.
if ($UserHome.EndsWith('\')) { $UserHome += '.' }
if ($CodexHome.EndsWith('\')) { $CodexHome += '.' }
if ($UserHome) { $installerArgs += "--user-home=$UserHome" }
if ($CodexHome) { $installerArgs += "--codex-home=$CodexHome" }
if ($Apply) { $installerArgs += '--apply' }
if ($DryRun) { $installerArgs += '--dry-run' }
if ($Rollback) { $installerArgs += '--rollback' }

& $pythonCommand.Source @installerArgs
exit $LASTEXITCODE
