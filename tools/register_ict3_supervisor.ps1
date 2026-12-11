$ErrorActionPreference = 'Stop'

$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\pythonw.exe'
$entrypoint = Join-Path $repo 'tools\run_ict3_supervisor.py'
$manager = Join-Path $repo 'server_lifecycle.py'
$taskName = 'ICT3_Server_Supervisor'

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "No existe el Pythonw esperado del proyecto: $python"
}
if (-not (Test-Path -LiteralPath $manager -PathType Leaf)) {
    throw "No existe el administrador esperado: $manager"
}
if (-not (Test-Path -LiteralPath $entrypoint -PathType Leaf)) {
    throw "No existe el lanzador diagnosticable: $entrypoint"
}

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
if ($identity.IsSystem -or $identity.User.Value -eq 'S-1-5-18') {
    throw 'No registres ICT 3.0 como LocalSystem. Abre PowerShell con la misma cuenta interactiva que ejecuta MT5.'
}

$expectedArguments = ('"{0}"' -f $entrypoint)
$expectedUser = $identity.Name

function Test-ExpectedSupervisorUser([string]$Name) {
    if ($Name -eq $identity.User.Value) { return $true }
    try {
        return ([Security.Principal.NTAccount]::new($Name)).Translate(
            [Security.Principal.SecurityIdentifier]).Value -eq $identity.User.Value
    } catch [Security.Principal.IdentityNotMappedException] {
        return $false
    }
}

function Test-ExpectedSupervisorTriggers($Triggers) {
    $logon = @($Triggers | Where-Object {
        $_.CimClass.CimClassName -eq 'MSFT_TaskLogonTrigger' -and $_.Enabled -and
            (Test-ExpectedSupervisorUser $_.UserId)
    })
    $monday = @($Triggers | Where-Object {
        $_.Id -eq 'EcuadorMonday' -and $_.Enabled -and
            $_.StartBoundary -eq '2020-01-06T00:00:00-05:00' -and
            $_.DaysOfWeek -eq 2 -and $_.WeeksInterval -eq 1
    })
    return $logon.Count -eq 1 -and $monday.Count -le 1 -and
        @($Triggers).Count -eq ($logon.Count + $monday.Count)
}

$existing = Get-ScheduledTask -TaskName $taskName -TaskPath '\' -ErrorAction SilentlyContinue
if ($existing) {
    $sameAction = @($existing.Actions).Count -eq 1 -and
        $existing.Actions[0].Execute -eq $python -and
        $existing.Actions[0].Arguments -eq $expectedArguments -and
        $existing.Actions[0].WorkingDirectory -eq $repo
    $samePrincipal = (Test-ExpectedSupervisorUser $existing.Principal.UserId) -and
        [string]$existing.Principal.LogonType -in @('InteractiveToken', 'Interactive') -and
        [string]$existing.Principal.RunLevel -in @('LeastPrivilege', 'Limited')
    $sameTrigger = Test-ExpectedSupervisorTriggers $existing.Triggers
    if (-not ($samePrincipal -and $sameTrigger) -or
        $existing.Actions[0].Execute -ne $python -or
        $existing.Actions[0].WorkingDirectory -ne $repo -or
        $existing.State -eq 'Running') {
        throw "Ya existe $taskName con una definición distinta. No se sobrescribió; inspecciónala manualmente."
    }
    if (-not $sameAction) {
        $legacyArguments = ('"{0}" supervisor' -f $manager)
        if ($existing.Actions[0].Arguments -ne $legacyArguments) {
            throw "La acción actual de $taskName no es la versión conocida; no se modificó."
        }
        if (Get-NetTCPConnection -LocalPort 8766 -State Listen -ErrorAction SilentlyContinue) {
            throw 'El puerto 8766 tiene un listener; no se modificó la tarea.'
        }
        $replacement = New-ScheduledTaskAction -Execute $python -Argument $expectedArguments `
            -WorkingDirectory $repo
        Set-ScheduledTask -TaskName $taskName -TaskPath '\' -Action $replacement | Out-Null
        $existing = Get-ScheduledTask -TaskName $taskName -TaskPath '\' -ErrorAction Stop
    }
}

# Migration gate: never create a second listener startup task when another
# project-owned definition still launches one of the legacy server entrypoints.
$serverTargetPattern = '(?i)(monitor_8766\.pyw|smc\.py.{0,16}\bserve\b|' +
    'server_lifecycle\.(py|ps1|cmd)|server_supervisor\.py|ict3_server_supervisor\.py|' +
    'run_ict3_supervisor\.py|abrir-smc\.cmd)'
$legacyServerTasks = foreach ($task in Get-ScheduledTask) {
    # A disabled legacy definition cannot launch a competing listener. The
    # running state is checked separately by the operator before migration.
    if (-not $task.Settings.Enabled) { continue }
    foreach ($taskAction in $task.Actions) {
        $actionText = @($taskAction.Execute, $taskAction.Arguments,
                        $taskAction.WorkingDirectory) -join ' '
        $normalizedAction = $actionText.Replace('/', '\')
        $referencesRepo = $normalizedAction.IndexOf($repo, [StringComparison]::OrdinalIgnoreCase) -ge 0
        $targetsServer = $normalizedAction -match $serverTargetPattern
        $isThisTask = ($task.TaskPath -eq '\' -and $task.TaskName -eq $taskName)
        if ($referencesRepo -and $targetsServer -and -not $isThisTask) {
            [pscustomobject]@{
                TaskPath = $task.TaskPath
                TaskName = $task.TaskName
                Execute = $taskAction.Execute
                Arguments = $taskAction.Arguments
                WorkingDirectory = $taskAction.WorkingDirectory
            }
        }
    }
}
if ($legacyServerTasks) {
    Write-Output 'Se encontraron tareas existentes que pueden iniciar ICT 3.0; no se registró otro supervisor:'
    $legacyServerTasks | Format-List TaskPath,TaskName,Execute,Arguments,WorkingDirectory | Out-String |
        Write-Output
    throw 'Inspecciona y migra deliberadamente las tareas indicadas. Este script no las detiene ni modifica.'
}

if (-not $existing) {
    $trigger = New-ScheduledTaskTrigger -AtLogOn -User $expectedUser
    $action = New-ScheduledTaskAction -Execute $python -Argument $expectedArguments `
        -WorkingDirectory $repo
    $principal = New-ScheduledTaskPrincipal -UserId $expectedUser `
        -LogonType Interactive -RunLevel Limited
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable `
        -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) `
        -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) `
        -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger `
        -Principal $principal -Settings $settings `
        -Description 'ICT 3.0 same-user interactive supervisor; MT5 session required.' | Out-Null
}

$registered = Get-ScheduledTask -TaskName $taskName -ErrorAction Stop
$info = Get-ScheduledTaskInfo -InputObject $registered
$valid = ($registered.Settings.Enabled -eq $true -and
          (Test-ExpectedSupervisorUser $registered.Principal.UserId) -and
          [string]$registered.Principal.LogonType -in @('InteractiveToken', 'Interactive') -and
          [string]$registered.Principal.RunLevel -in @('LeastPrivilege', 'Limited') -and
          (Test-ExpectedSupervisorTriggers $registered.Triggers) -and
          @($registered.Actions).Count -eq 1 -and
          $registered.Actions[0].Execute -eq $python -and
          $registered.Actions[0].Arguments -eq $expectedArguments -and
          $registered.Actions[0].WorkingDirectory -eq $repo)
if (-not $valid) {
    throw "La tarea $taskName existe, pero su definición efectiva no coincide con la especificación."
}

[pscustomobject]@{
    TaskName = $registered.TaskName
    State = [string]$registered.State
    Enabled = $registered.Settings.Enabled
    User = $registered.Principal.UserId
    LogonType = [string]$registered.Principal.LogonType
    RunLevel = [string]$registered.Principal.RunLevel
    Triggers = @($registered.Triggers | Select-Object Id,StartBoundary,
        @{N='Kind';E={$_.CimClass.CimClassName}})
    Execute = $registered.Actions[0].Execute
    Arguments = $registered.Actions[0].Arguments
    WorkingDirectory = $registered.Actions[0].WorkingDirectory
    RestartCount = $registered.Settings.RestartCount
    RestartInterval = $registered.Settings.RestartInterval
    StartWhenAvailable = $registered.Settings.StartWhenAvailable
    LastRunTime = $info.LastRunTime.ToString('o')
    NextRunTime = $info.NextRunTime.ToString('o')
    LastTaskResult = $info.LastTaskResult
} | ConvertTo-Json -Depth 4
