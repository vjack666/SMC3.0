$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$runner = Join-Path $PSScriptRoot 'ejecutar_certificacion_0840.cmd'
if (-not (Test-Path -LiteralPath $runner -PathType Leaf)) {
    throw "Missing runner: $runner"
}
$taskName = 'ICT3_Londres_0840_CERT'
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
if ($identity.IsSystem -or $identity.User.Value -eq 'S-1-5-18') {
    throw 'Registra la certificación con la cuenta interactiva del usuario MT5, no como LocalSystem.'
}
$existing = Get-ScheduledTask -TaskName $taskName -TaskPath '\' -ErrorAction SilentlyContinue
if ($existing) {
    throw "Ya existe $taskName. No se sobrescribió; inspecciona su trigger, acción y principal antes de continuar."
}
$principal = New-ScheduledTaskPrincipal -UserId $identity.Name `
    -LogonType Interactive -RunLevel Limited
$triggers = @(
    New-ScheduledTaskTrigger -Daily -At '02:40'
    New-ScheduledTaskTrigger -Daily -At '03:40'
)
$action = New-ScheduledTaskAction -Execute $env:ComSpec `
    -Argument ('/c ""{0}""' -f $runner) -WorkingDirectory $repo
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable `
    -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10) `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $taskName -TaskPath '\' -Action $action -Trigger $triggers `
    -Principal $principal -Settings $settings `
    -Description 'ICT 3.0: independent remote certification after London 08:15 cutoff.' | Out-Null
$task = Get-ScheduledTask -TaskName $taskName -TaskPath '\'
$info = Get-ScheduledTaskInfo -InputObject $task
[pscustomobject]@{
    TaskPath = $task.TaskPath
    TaskName = $task.TaskName
    State = [string]$task.State
    Enabled = $task.Settings.Enabled
    User = $task.Principal.UserId
    LogonType = [string]$task.Principal.LogonType
    RunLevel = [string]$task.Principal.RunLevel
    Execute = $task.Actions[0].Execute
    Arguments = $task.Actions[0].Arguments
    WorkingDirectory = $task.Actions[0].WorkingDirectory
    TriggerTimesGuayaquil = @('02:40 (08:40 London in BST)', '03:40 (08:40 London in GMT)')
    LastRunTime = $info.LastRunTime.ToString('o')
    LastTaskResult = $info.LastTaskResult
} | ConvertTo-Json -Depth 3
