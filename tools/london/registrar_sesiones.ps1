[CmdletBinding(SupportsShouldProcess)]
param(
    [switch]$Register,
    [switch]$Activate,
    [string]$Python
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path

function Resolve-PythonExecutable {
    param(
        [AllowEmptyString()][string]$Candidate,
        [Parameter(Mandatory)][string]$Repository
    )

    # A relative -Python value is relative to the checkout, not the caller's
    # current directory. This keeps a passive plan reproducible from a clean
    # worktree and avoids resolving against an unrelated working directory.
    $paths = @()
    if ($Candidate) {
        if ([IO.Path]::IsPathRooted($Candidate)) {
            $paths += $Candidate
        } else {
            $paths += (Join-Path $Repository $Candidate)
            $paths += $Candidate
        }
    } else {
        $paths += (Join-Path $Repository '.venv\Scripts\python.exe')
    }

    foreach ($path in $paths) {
        $resolved = Resolve-Path -LiteralPath $path -ErrorAction SilentlyContinue
        if ($resolved -and -not (Test-Path -LiteralPath $resolved.Path -PathType Container)) {
            return $resolved.Path
        }
    }

    # Permit an explicitly named interpreter on PATH (for example, a managed
    # Python install) while retaining a clear error for missing executables.
    if ($Candidate -and -not [IO.Path]::IsPathRooted($Candidate)) {
        $command = Get-Command $Candidate -CommandType Application -ErrorAction SilentlyContinue |
            Select-Object -First 1
        if ($command) {
            return $command.Source
        }
    }

    $hint = if ($Candidate) { "-Python '$Candidate'" } else { "el entorno .venv del checkout" }
    throw "No se encontró un ejecutable de Python para $hint. Usa -Python con una ruta absoluta o relativa al checkout."
}

$Python = Resolve-PythonExecutable -Candidate $Python -Repository $repo
$schedule = Join-Path $PSScriptRoot 'session_schedule.py'
$dispatcher = Join-Path $PSScriptRoot 'session_dispatch.py'
$requiredFiles = @($schedule, $dispatcher, (Join-Path $PSScriptRoot 'run_daily.py'))
$missingFiles = @($requiredFiles | Where-Object { -not (Test-Path -LiteralPath $_ -PathType Leaf) })
if ($missingFiles) {
    throw "Faltan referencias del planificador: $($missingFiles -join ', ')"
}
$taskPlanJson = & $Python $schedule
if ($LASTEXITCODE -ne 0) {
    throw 'No se pudo calcular el horario de sesiones. Comprueba Python y sus zonas IANA.'
}
$taskPlan = $taskPlanJson | ConvertFrom-Json
if ($Register -and $Activate) {
    throw 'Usa -Register para preparar tareas deshabilitadas o -Activate para el corte; no ambos.'
}
if (-not $Register -and -not $Activate) {
    $taskPlan | ConvertTo-Json -Depth 6
    return
}

$legacyNames = @(
    'ICT3_Londres_0815', 'ICT3_Londres_0815_BST', 'ICT3_Londres_0815_GMT',
    'ICT3_Londres_0830', 'ICT3_Londres_0830_BST', 'ICT3_Londres_0830_GMT',
    'ICT3_Londres_0840_CERT', 'ICT3_NewYork_EDT', 'ICT3_NewYork_EST'
)
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
if ($identity.IsSystem) {
    throw 'Usa la cuenta interactiva del mismo usuario que ejecuta MT5.'
}
$principal = New-ScheduledTaskPrincipal -UserId $identity.Name -LogonType Interactive -RunLevel Limited

function Assert-NoNearSessionTrigger {
    param([Parameter(Mandatory)]$Plan)
    $now = [DateTimeOffset]::UtcNow
    foreach ($entry in $Plan) {
        foreach ($utcTime in $entry.utc_times) {
            $clock = [TimeSpan]::ParseExact([string]$utcTime, 'hh\:mm', [Globalization.CultureInfo]::InvariantCulture)
            for ($offset = 0; $offset -le 6; $offset++) {
                $day = $now.UtcDateTime.Date.AddDays($offset)
                if ($day.DayOfWeek -in @([DayOfWeek]::Saturday, [DayOfWeek]::Sunday)) { continue }
                $instant = [DateTimeOffset]::new($day.Add($clock), [TimeSpan]::Zero)
                $until = $instant - $now
                if ($until -ge [TimeSpan]::Zero -and $until -lt [TimeSpan]::FromMinutes(5)) {
                    throw 'No hagas el corte a menos de cinco minutos de una ventana programada.'
                }
            }
        }
    }
}

function Get-SessionTaskDefinition {
    param([Parameter(Mandatory)]$Entry, [switch]$Staged)
    $taskName = "ICT3_Session_$($Entry.session)_$($Entry.phase)"
    $log = Join-Path $repo "data\ict3_schedule\$($Entry.session)_$($Entry.phase).jsonl"
    $action = New-ScheduledTaskAction -Execute $Python -WorkingDirectory $repo -Argument (
        '"{0}" --repo "{1}" --session {2} --phase {3} --log "{4}"' -f
        $dispatcher, $repo, $Entry.session, $Entry.phase, $log
    )
    $triggers = @(
        foreach ($utcTime in $Entry.utc_times) {
            $trigger = New-ScheduledTaskTrigger -Weekly -WeeksInterval 1 -At '00:00' -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday
            $trigger.StartBoundary = "2020-01-06T${utcTime}:00Z"
            $trigger
        }
    )
    $settingsArgs = @{
        MultipleInstances = 'IgnoreNew'
        ExecutionTimeLimit = New-TimeSpan -Minutes 30
        AllowStartIfOnBatteries = $true
        DontStopIfGoingOnBatteries = $true
        # Staged tasks cannot catch up or run before the explicit cutover.
        StartWhenAvailable = (-not $Staged -and $Entry.phase -eq 'capture')
    }
    return @{
        TaskName = $taskName
        TaskPath = '\'
        Action = $action
        Trigger = $triggers
        Settings = New-ScheduledTaskSettingsSet @settingsArgs
        Principal = $principal
    }
}

$replacementNames = @($taskPlan | ForEach-Object { "ICT3_Session_$($_.session)_$($_.phase)" })
$legacyTasks = @(Get-ScheduledTask -TaskPath '\' -ErrorAction SilentlyContinue |
    Where-Object { $_.TaskName -in $legacyNames })
$replacementTasks = @(Get-ScheduledTask -TaskPath '\' -ErrorAction SilentlyContinue |
    Where-Object { $_.TaskName -in $replacementNames })

if ($WhatIfPreference) {
    $taskPlan | ConvertTo-Json -Depth 6
    return
}

Assert-NoNearSessionTrigger -Plan $taskPlan

if ($Register) {
    $activeReplacement = @($replacementTasks | Where-Object { $_.State -ne 'Disabled' })
    if ($activeReplacement) {
        throw "Las tareas de reemplazo ya están activas; no se sobrescriben: $($activeReplacement.TaskName -join ', ')"
    }
    foreach ($entry in $taskPlan) {
        $task = Get-SessionTaskDefinition -Entry $entry -Staged
        $taskName = $task.TaskName
        if ($PSCmdlet.ShouldProcess($taskName, 'Preparar tarea deshabilitada de ICT 3.0')) {
            Register-ScheduledTask @task -Force | Out-Null
            Disable-ScheduledTask -TaskName $taskName -TaskPath '\' | Out-Null
        }
    }
    $staged = @(Get-ScheduledTask -TaskPath '\' -ErrorAction SilentlyContinue |
        Where-Object { $_.TaskName -in $replacementNames -and $_.State -eq 'Disabled' })
    if ($staged.Count -ne $replacementNames.Count) {
        throw "Preparación incompleta: $($staged.Count)/$($replacementNames.Count) tareas de reemplazo quedaron deshabilitadas. Las tareas anteriores siguen intactas."
    }
    [pscustomobject]@{ status = 'STAGED_DISABLED'; tasks = $replacementNames; legacy_tasks_preserved = $legacyTasks.TaskName }
    return
}

# Cutover is a separate explicit step: prove every replacement is staged,
# enable and verify the complete set, then retire legacy schedules. On any
# failure, restore the legacy enabled set and disable the replacements.
if ($replacementTasks.Count -ne $replacementNames.Count -or
    @($replacementTasks | Where-Object { $_.State -ne 'Disabled' }).Count -ne $replacementNames.Count) {
    throw 'Primero prepara todas las tareas con -Register; se conservan las tareas anteriores.'
}
if (@($legacyTasks | Where-Object { $_.State -eq 'Running' })) {
    throw 'Hay una tarea publicadora anterior en ejecución; espera su finalización antes del corte.'
}
$legacyEnabled = @($legacyTasks | Where-Object { $_.State -ne 'Disabled' })
$activated = [System.Collections.Generic.List[string]]::new()
$retired = [System.Collections.Generic.List[string]]::new()
try {
    foreach ($entry in $taskPlan) {
        $task = Get-SessionTaskDefinition -Entry $entry
        Set-ScheduledTask -TaskName $task.TaskName -TaskPath '\' -Settings $task.Settings | Out-Null
        Enable-ScheduledTask -TaskName $task.TaskName -TaskPath '\' | Out-Null
        $current = Get-ScheduledTask -TaskName $task.TaskName -TaskPath '\'
        if ($current.State -ne 'Ready') { throw "La tarea $($task.TaskName) no quedó lista." }
        $activated.Add($task.TaskName)
    }
    foreach ($old in $legacyEnabled) {
        Disable-ScheduledTask -TaskName $old.TaskName -TaskPath '\' | Out-Null
        $retired.Add($old.TaskName)
    }
    $remaining = @(Get-ScheduledTask -TaskPath '\' |
        Where-Object { $_.TaskName -in $legacyNames -and $_.State -ne 'Disabled' })
    if ($remaining) { throw "Siguen activas tareas antiguas: $($remaining.TaskName -join ', ')" }
} catch {
    foreach ($name in $retired) { Enable-ScheduledTask -TaskName $name -TaskPath '\' -ErrorAction SilentlyContinue | Out-Null }
    foreach ($name in $activated) { Disable-ScheduledTask -TaskName $name -TaskPath '\' -ErrorAction SilentlyContinue | Out-Null }
    throw "Corte revertido: $_"
}

[pscustomobject]@{ status = 'CUTOVER_VERIFIED'; replacement_tasks = $replacementNames; retired_legacy_tasks = $legacyEnabled.TaskName }
