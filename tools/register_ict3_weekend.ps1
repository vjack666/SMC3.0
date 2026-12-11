param([switch]$Install)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\pythonw.exe'
$entrypoint = Join-Path $repo 'tools\run_ict3_supervisor.py'
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$userSid = $identity.User.Value
$taskName = 'ICT3_Weekend_Reconcile'
$supervisorName = 'ICT3_Server_Supervisor'
$mondayId = 'EcuadorMonday'
$fridayBoundary = '2020-01-03T15:00:00-05:00'
$mondayBoundary = '2020-01-06T00:00:00-05:00'
$reconcileArguments = '"{0}" weekly-cycle' -f $entrypoint
$legacyArguments = '"{0}" reconcile-weekend' -f $entrypoint
$resumeSubscription = '<QueryList><Query Id="0" Path="System"><Select Path="System">*[System[Provider[@Name="Microsoft-Windows-Power-Troubleshooter"] and EventID=1]]</Select></Query></QueryList>'

function Get-Ict3AccountSid([string]$Name) {
    if ($Name -match '^S-1-') { return $Name }
    return ([Security.Principal.NTAccount]::new($Name)).Translate(
        [Security.Principal.SecurityIdentifier]).Value
}

function Test-Ict3TaskAction($Task, [string]$Arguments) {
    return @($Task.Actions).Count -eq 1 -and
        $Task.Actions[0].Execute -eq $python -and
        $Task.Actions[0].Arguments -eq $Arguments -and
        $Task.Actions[0].WorkingDirectory -eq $repo -and
        (Get-Ict3AccountSid $Task.Principal.UserId) -eq $userSid -and
        [string]$Task.Principal.LogonType -in @('InteractiveToken', 'Interactive') -and
        [string]$Task.Principal.RunLevel -in @('LeastPrivilege', 'Limited') -and
        $Task.Settings.Enabled -and $Task.Settings.StartWhenAvailable -and
        [string]$Task.Settings.MultipleInstances -eq 'IgnoreNew'
}

function Test-Ict3ReconcileTask($Task, [bool]$WithMonday, [switch]$Legacy) {
    $expectedArguments = if ($Legacy) { $legacyArguments } else { $reconcileArguments }
    if (-not (Test-Ict3TaskAction $Task $expectedArguments)) { return $false }
    $triggers = @{}
    foreach ($trigger in $Task.Triggers) {
        if (-not $trigger.Id) { return $false }
        $triggers[$trigger.Id] = $trigger
    }
    $friday = $triggers['EcuadorFriday']
    $logon = $triggers['AccountLogon']
    $unlock = $triggers['AccountUnlock']
    $resume = $triggers['PowerResume']
    $monday = $triggers[$mondayId]
    $mondayMatches = if ($WithMonday) {
        $monday.Enabled -and $monday.StartBoundary -eq $mondayBoundary -and
            $monday.DaysOfWeek -eq 2 -and $monday.WeeksInterval -eq 1
    } else { -not $monday }
    return @($Task.Triggers).Count -eq (4 + [int]$WithMonday) -and $mondayMatches -and
        $friday.Enabled -and $friday.StartBoundary -eq $fridayBoundary -and
        $friday.DaysOfWeek -eq 32 -and $friday.WeeksInterval -eq 1 -and
        $logon.Enabled -and (Get-Ict3AccountSid $logon.UserId) -eq $userSid -and
        $unlock.Enabled -and $unlock.StateChange -eq 8 -and
        (Get-Ict3AccountSid $unlock.UserId) -eq $userSid -and
        $resume.Enabled -and $resume.Subscription -eq $resumeSubscription -and
        $Task.Settings.ExecutionTimeLimit -eq 'PT5M' -and
        -not $Task.Settings.DisallowStartIfOnBatteries -and
        -not $Task.Settings.StopIfGoingOnBatteries
}

if ($identity.IsSystem) {
    throw 'Ejecuta el instalador con la cuenta interactiva que ejecuta ICT 3.0 y MT5.'
}
foreach ($file in @($python, $entrypoint, (Join-Path $repo 'ict3_weekend.py'))) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        throw "No se encontro el archivo de ICT 3.0: $file"
    }
}

$supervisor = Get-ScheduledTask -TaskPath '\' -TaskName $supervisorName
if (-not (Test-Ict3TaskAction $supervisor ('"{0}"' -f $entrypoint))) {
    throw "La tarea $supervisorName no coincide con el supervisor esperado."
}
$logonTriggers = @($supervisor.Triggers | Where-Object {
    $_.CimClass.CimClassName -eq 'MSFT_TaskLogonTrigger' -and $_.Enabled -and
        (Get-Ict3AccountSid $_.UserId) -eq $userSid
})
$mondays = @($supervisor.Triggers | Where-Object {
    $_.Id -eq $mondayId -and $_.Enabled -and $_.StartBoundary -eq $mondayBoundary -and
        $_.DaysOfWeek -eq 2 -and $_.WeeksInterval -eq 1
})
if ($logonTriggers.Count -ne 1 -or $mondays.Count -gt 1 -or
        @($supervisor.Triggers).Count -ne ($logonTriggers.Count + $mondays.Count)) {
    throw "Examina los disparadores de $supervisorName antes de anadir el lunes."
}

$existing = Get-ScheduledTask -TaskPath '\' -TaskName $taskName -ErrorAction SilentlyContinue
$withMonday = $mondays.Count -eq 0
$legacy = $existing -and (Test-Ict3ReconcileTask $existing $false -Legacy)
if ($existing -and -not $legacy -and -not (Test-Ict3ReconcileTask $existing $withMonday)) {
    throw "Ya existe $taskName con una definicion diferente. Revisala antes de continuar."
}

$pythonXml = [Security.SecurityElement]::Escape($python)
$argumentsXml = [Security.SecurityElement]::Escape($reconcileArguments)
$repoXml = [Security.SecurityElement]::Escape($repo)
$resumeXml = [Security.SecurityElement]::Escape($resumeSubscription)
$mondayTrigger = if ($withMonday) {
    @"
    <CalendarTrigger id="$mondayId">
      <StartBoundary>$mondayBoundary</StartBoundary>
      <ScheduleByWeek><WeeksInterval>1</WeeksInterval><DaysOfWeek><Monday /></DaysOfWeek></ScheduleByWeek>
    </CalendarTrigger>
"@
}
$definition = @"
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>ICT 3.0: cierre semanal y reconciliacion de descanso.</Description></RegistrationInfo>
  <Triggers>
    <CalendarTrigger id="EcuadorFriday">
      <StartBoundary>$fridayBoundary</StartBoundary>
      <ScheduleByWeek><WeeksInterval>1</WeeksInterval><DaysOfWeek><Friday /></DaysOfWeek></ScheduleByWeek>
    </CalendarTrigger>
$mondayTrigger
    <LogonTrigger id="AccountLogon"><UserId>$userSid</UserId></LogonTrigger>
    <SessionStateChangeTrigger id="AccountUnlock">
      <UserId>$userSid</UserId><StateChange>SessionUnlock</StateChange>
    </SessionStateChangeTrigger>
    <EventTrigger id="PowerResume"><Subscription>$resumeXml</Subscription></EventTrigger>
  </Triggers>
  <Principals>
    <Principal id="InteractiveAccount">
      <UserId>$userSid</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <ExecutionTimeLimit>PT5M</ExecutionTimeLimit>
  </Settings>
  <Actions Context="InteractiveAccount">
    <Exec><Command>$pythonXml</Command><Arguments>$argumentsXml</Arguments><WorkingDirectory>$repoXml</WorkingDirectory></Exec>
  </Actions>
</Task>
"@

# TASK_VALIDATE_ONLY checks the XML against the local Scheduler without installing it.
$service = New-Object -ComObject Schedule.Service
$service.Connect()
$folder = $service.GetFolder('\')
$null = $folder.RegisterTask($null, $definition, 1, $userSid, $null, 3, $null)

$backup = $null
if ($Install) {
    if ($legacy) {
        $backupDir = Join-Path $repo 'runtime\ict3-server-lifecycle\task-backups'
        $null = New-Item -Path $backupDir -ItemType Directory -Force
        $backup = Join-Path $backupDir ("$taskName-{0}.xml" -f [guid]::NewGuid())
        Export-ScheduledTask -TaskPath '\' -TaskName $taskName -ErrorAction Stop |
            Set-Content -LiteralPath $backup -Encoding Unicode
    }

    try {
        if (-not $existing -or $legacy) {
            Register-ScheduledTask -TaskPath '\' -TaskName $taskName -Xml $definition -Force:$legacy -ErrorAction Stop | Out-Null
        }
        $registered = Get-ScheduledTask -TaskPath '\' -TaskName $taskName -ErrorAction Stop
        if (-not (Test-Ict3ReconcileTask $registered $withMonday)) {
            throw "La definicion registrada de $taskName requiere revision."
        }
    } catch {
        if ($backup) {
            $previousXml = Get-Content -LiteralPath $backup -Raw
            Register-ScheduledTask -TaskPath '\' -TaskName $taskName -Xml $previousXml -Force -ErrorAction Stop | Out-Null
        }
        throw
    }
}

[pscustomobject]@{
    Installed = [bool]$Install
    ReconcileTask = $taskName
    Action = "$python $reconcileArguments"
    FridayEcuador = $fridayBoundary
    CatchUp = 'StartWhenAvailable; logon; unlock; power resume'
    Supervisor = $supervisorName
    MondayEcuador = $mondayBoundary
    MondayTask = if ($withMonday) { $taskName } else { $supervisorName }
    ReconcileTaskBackup = $backup
    Principal = $identity.Name
    NextReconciliationLocal = if ($Install) {
        (Get-ScheduledTaskInfo -TaskPath '\' -TaskName $taskName).NextRunTime
    }
} | ConvertTo-Json
