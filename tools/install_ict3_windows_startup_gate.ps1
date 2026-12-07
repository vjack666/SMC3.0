param([switch]$Instalar)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$gate = Join-Path $PSScriptRoot 'ict3_windows_startup_gate.ps1'
$python = Join-Path $root '.venv\Scripts\pythonw.exe'
$entry = Join-Path $PSScriptRoot 'run_ict3_supervisor.py'
$ps = Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
$legacy = Get-ScheduledTask -TaskName 'SMC3_8766_Monitor' -TaskPath '\'
if ($legacy.State -ne 'Disabled') { throw 'Legacy is not disabled; nothing changed.' }
if (-not (Test-Path -LiteralPath $gate -PathType Leaf)) { throw 'Startup gate not found.' }
$names = @('ICT3_Server_Supervisor','ICT3_Weekend_Reconcile')
$changes = @()
$before = @{}
for ($i=0; $i -lt $names.Count; $i++) {
    $n = $names[$i]
    $t = Get-ScheduledTask -TaskName $n -TaskPath '\'
    $mode = @('Supervisor','WeeklyCycle')[$i]
    $original = ('"{0}"' -f $entry)
    if ($i -eq 1) { $original += ' weekly-cycle' }
    $desired = ('-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy RemoteSigned -File "{0}" -Mode {1}' -f $gate,$mode)
    if ($t.State -ne 'Ready' -or @($t.Actions).Count -ne 1 -or $t.Actions[0].WorkingDirectory -ine $root) {
        throw "Unexpected task state or working directory: $n"
    }
    [xml]$xml = $before[$n] = Export-ScheduledTask -TaskName $n -TaskPath '\'
    if ($t.Actions[0].Execute -ieq $ps -and $t.Actions[0].Arguments -ceq $desired) { continue }
    if ($t.Actions[0].Execute -ine $python -or $t.Actions[0].Arguments -cne $original) {
        throw "Unexpected task action: $n"
    }
    $changes += [pscustomobject]@{Name=$n; Old=$t.Actions; New=(New-ScheduledTaskAction -Execute $ps -Argument $desired -WorkingDirectory $root);
           Signature=(@($xml.Task.Triggers.OuterXml,$xml.Task.Principals.OuterXml,$xml.Task.Settings.OuterXml) -join '|')}
}
if (-not $Instalar) { "Validado; tareas pendientes: $($changes.Count). No se cambio ninguna."; return }
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Open PowerShell as administrator on the same Windows account.' }
if ([Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners().Port -contains 8766) {
    throw 'ICT port is active; no task was modified.'
}
if (-not $changes.Count) { 'Already installed. No changes.'; return }
$backup=Join-Path $env:LOCALAPPDATA ('ICT3\task-backups\startup-gate-'+(Get-Date -Format yyyyMMdd-HHmmss))
$null=New-Item -Path $backup -ItemType Directory
foreach($c in $changes){ $before[$c.Name] | Set-Content -LiteralPath (Join-Path $backup ($c.Name+'.xml')) -Encoding Unicode }
$applied=@()
try {
    foreach($c in $changes){
        Set-ScheduledTask -TaskName $c.Name -TaskPath '\' -Action $c.New | Out-Null
        $applied += $c
        $live = Get-ScheduledTask -TaskName $c.Name -TaskPath '\'
        [xml]$xml = Export-ScheduledTask -TaskName $c.Name -TaskPath '\'
        $sig = @($xml.Task.Triggers.OuterXml,$xml.Task.Principals.OuterXml,$xml.Task.Settings.OuterXml) -join '|'
        if ($live.Actions[0].Execute -ine $ps -or $live.Actions[0].Arguments -cne $c.New.Arguments -or $sig -cne $c.Signature) {
            throw "Effective task did not match: $($c.Name)"
        }
    }
} catch {
    $failure=$_
    foreach($c in $applied){ Set-ScheduledTask -TaskName $c.Name -TaskPath '\' -Action $c.Old -ErrorAction Continue | Out-Null }
    throw $failure
}
"Installed without starting ICT or Legacy. Backups: $backup"
