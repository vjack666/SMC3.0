param(
    [ValidateSet('Supervisor','WeeklyCycle')][string]$Mode = 'Supervisor',
    [switch]$CheckOnly,
    [DateTimeOffset]$At = [DateTimeOffset]::UtcNow,
    [switch]$Listening
)
$ErrorActionPreference = 'Stop'

function Get-Ict3LaunchDecision([DateTimeOffset]$Moment, [string]$TaskMode, [bool]$PortOpen) {
    $ec = $Moment.ToOffset([TimeSpan]::FromHours(-5))
    $weekend = $ec.DayOfWeek -in @('Saturday','Sunday') -or
        ($ec.DayOfWeek -eq 'Friday' -and $ec.Hour -ge 15)
    if ($weekend) {
        if ($TaskMode -eq 'WeeklyCycle' -and $PortOpen) { return 'ReconcileOnly' }
        return 'WeekendOff'
    }
    if ($TaskMode -eq 'WeeklyCycle' -and $ec.DayOfWeek -ne 'Monday') { return 'NoWeeklyAction' }
    return 'Normal'
}

if ($CheckOnly) {
    Get-Ict3LaunchDecision $At $Mode ([bool]$Listening)
    return
}

$now = [DateTimeOffset]::UtcNow
$portOpen = $false
if ((Get-Ict3LaunchDecision $now $Mode $false) -eq 'WeekendOff' -and $Mode -eq 'WeeklyCycle') {
    # Only the existing authenticated lifecycle can reconcile an active listener.
    $portOpen = [bool]([Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners() |
        Where-Object {$_.Port -eq 8766} | Select-Object -First 1)
}
$decision = Get-Ict3LaunchDecision $now $Mode $portOpen
function Write-Ict3GateLog([string]$Event) {
    try {
        $logDir = Join-Path $env:LOCALAPPDATA 'ICT3\logs'
        $null = New-Item -Path $logDir -ItemType Directory -Force
        Add-Content -LiteralPath (Join-Path $logDir 'windows-startup-gate.log') -Encoding UTF8 -Value (
            '{0} {1} {2}' -f $now.ToString('o'), $Mode, $Event)
    } catch { [Console]::Error.WriteLine('ICT3: Windows gate log unavailable.') }
}
if ($decision -ne 'Normal' -and $decision -ne 'ReconcileOnly') {
    if ($decision -eq 'WeekendOff') { Write-Ict3GateLog 'WEEKEND_OFF: ICT 3.0 and Legacy not launched' }
    exit 0
}
$repo = Split-Path -Parent $PSScriptRoot
$venv = Join-Path $repo '.venv'
$python = Join-Path $venv 'Scripts\pythonw.exe'
$entry = Join-Path $repo 'tools\run_ict3_supervisor.py'
$cfg = Join-Path $venv 'pyvenv.cfg'
$pythonHome = if (Test-Path -LiteralPath $cfg -PathType Leaf) {
    Get-Content -LiteralPath $cfg | Where-Object {$_ -match '^\s*home\s*='} |
        Select-Object -First 1 | ForEach-Object {($_ -replace '^\s*home\s*=\s*','').Trim()}
}
if (-not $pythonHome -or -not (Test-Path -LiteralPath (Join-Path $pythonHome 'python.exe') -PathType Leaf) -or
    -not (Test-Path -LiteralPath $python -PathType Leaf) -or
    -not (Test-Path -LiteralPath $entry -PathType Leaf)) {
    Write-Ict3GateLog 'PYTHON_BASE_MISSING: no launcher or Legacy invoked'
    exit 11
}
$arguments = @($entry)
if ($decision -eq 'ReconcileOnly') { $arguments += 'reconcile-weekend' }
elseif ($Mode -eq 'WeeklyCycle') { $arguments += 'weekly-cycle' }
& $python @arguments
exit $LASTEXITCODE
