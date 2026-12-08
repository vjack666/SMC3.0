[CmdletBinding(SupportsShouldProcess)]
param(
    [switch]$Register,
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
if (-not $Register) {
    $taskPlan | ConvertTo-Json -Depth 6
    return
}

$legacyNames = @(
    'ICT3_Londres_0815', 'ICT3_Londres_0815_BST', 'ICT3_Londres_0815_GMT',
    'ICT3_Londres_0830', 'ICT3_Londres_0830_BST', 'ICT3_Londres_0830_GMT',
    'ICT3_Londres_0840_CERT', 'ICT3_NewYork_EDT', 'ICT3_NewYork_EST'
)
$legacyEnabled = Get-ScheduledTask -TaskPath '\' |
    Where-Object { $_.TaskName -in $legacyNames -and $_.Settings.Enabled }
if ($legacyEnabled) {
    throw "Deshabilita las tareas anteriores para evitar duplicados: $($legacyEnabled.TaskName -join ', ')"
}

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
if ($identity.IsSystem) {
    throw 'Usa la cuenta interactiva del mismo usuario que ejecuta MT5.'
}
$principal = New-ScheduledTaskPrincipal -UserId $identity.Name -LogonType Interactive -RunLevel Limited
foreach ($entry in $taskPlan) {
    $taskName = "ICT3_Session_$($entry.session)_$($entry.phase)"
    $log = Join-Path $repo "data\ict3_schedule\$($entry.session)_$($entry.phase).jsonl"
    $action = New-ScheduledTaskAction -Execute $Python -WorkingDirectory $repo -Argument (
        '"{0}" --repo "{1}" --session {2} --phase {3} --log "{4}"' -f
        $dispatcher, $repo, $entry.session, $entry.phase, $log
    )
    $triggers = @(
        foreach ($utcTime in $entry.utc_times) {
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
        StartWhenAvailable = $entry.phase -eq 'capture'
    }
    $task = @{
        TaskName = $taskName
        TaskPath = '\'
        Action = $action
        Trigger = $triggers
        Settings = New-ScheduledTaskSettingsSet @settingsArgs
        Principal = $principal
    }
    if ($PSCmdlet.ShouldProcess($taskName, 'Registrar la sesión de ICT 3.0')) {
        Register-ScheduledTask @task -Force | Select-Object TaskName, State
    }
}
