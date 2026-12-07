# Ciclo de vida local del servidor ICT 3.0

La [guía del ciclo semanal y escritorio](VALIDACION_CICLO_SEMANAL.md)
documenta la instalación actual, el cierre del viernes, el arranque del
lunes y la apertura manual de fin de semana. Las instrucciones de
migración que siguen conservan el historial del supervisor.

## Objetivo y límites

ICT 3.0 debe administrarse con un supervisor por usuario dentro de la sesión
interactiva de Windows que mantiene abierto MT5. No se registra como
`LocalSystem` ni como servicio no interactivo: `diario.connection()` requiere
conectarse al terminal MT5 de esa cuenta.

El administrador permite `start`, `stop`, `restart`, `status`, `health`, `reload`,
`open-app` y `reconcile-weekend`. Las operaciones de ciclo de vida se realizan
por IPC. El panel continúa enlazado a `127.0.0.1`. El canal administrativo usa un
named pipe local con ACL para el SID del usuario, validación HMAC y solicitudes
de vida corta. Las órdenes siguen deshabilitadas:

```text
mode = OBSERVE_ONLY_NO_ORDER
entry_authorized = false
```

La instancia administrada posee su proceso servidor a través de pipes privados
de stdin/stdout. `stop` y `restart` envían un mensaje fijo `STOP` a stdin y
esperan que `HTTPServer.shutdown()` cierre el servidor y que los contextos
detengan los monitores. Si el proceso no confirma el apagado dentro del límite,
el supervisor lo deja intacto y no inicia un segundo proceso en 8766. No usa
`Stop-Process`, `taskkill` ni mata un PID reutilizado.

## Comandos canónicos

Desde la raíz del repositorio, con el Python de `.venv`:

```powershell
.venv\Scripts\python.exe server_lifecycle.py start
.venv\Scripts\python.exe server_lifecycle.py status
.venv\Scripts\python.exe server_lifecycle.py health
.venv\Scripts\python.exe server_lifecycle.py restart
.venv\Scripts\python.exe server_lifecycle.py reload
.venv\Scripts\python.exe server_lifecycle.py stop
```

`reload` corre la lista fija de pruebas de predespliegue. Si una falla, conserva
la instancia actual. Antes de un reinicio controlado se guarda una copia local
con hashes de los archivos de estado de monitor/avisos, marcajes y grafo. Esa
copia es evidencia de respaldo: no se restaura automáticamente ni convierte
datos viejos en datos frescos.

`status` informa la identidad del supervisor y su proceso hijo, versión fuente,
revisión HTTP y estado del puerto. `health` comprueba además el estado real de
MT5 y las invariantes de observación. Un HTTP 200 sin coincidencia de revisión
no se considera activación.

## Primera instalación de inicio automático

El supervisor debe iniciar al iniciar sesión el usuario de MT5. No se usa un
servicio Windows ni `LocalSystem`. El registro es idempotente cuando la tarea
existente coincide exactamente. Antes de crearla, el script enumera las tareas
habilitadas que referencian este repositorio y ejecutan `monitor_8766.pyw`,
`smc.py serve`, `abrir-smc.cmd` o un lanzador de ciclo de vida conocido. Si
encuentra otra definición habilitada, imprime su ruta, nombre, ejecutable,
argumentos y carpeta de trabajo, y se detiene. Una definición legacy ya
deshabilitada no bloquea el registro. El script no detiene, elimina, deshabilita
ni reemplaza ninguna tarea.

En PowerShell abierto como el mismo usuario interactivo que usa MT5, ejecuta:

```powershell
Set-Location 'C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0'
& '.\tools\register_ict3_supervisor.ps1'
```

La tarea creada es `ICT3_Server_Supervisor`: disparador al iniciar sesión,
principal `Interactive`, nivel `Limited`, `pythonw.exe` del proyecto lanzando
`tools\run_ict3_supervisor.py` (registra inicio/error aun sin consola),
directorio de trabajo del repositorio, `StartWhenAvailable` y hasta tres
reinicios del supervisor separados por un minuto. Si Windows devuelve acceso
denegado, vuelve a ejecutar el mismo script desde PowerShell elevado **con la
misma cuenta**, no con credenciales de otro usuario. El script no cambia las
tareas existentes de Londres/Nueva York ni la tarea independiente de 07:45.

Si el preflight muestra una tarea anterior como `monitor_8766.pyw` o
`abrir-smc.cmd`, conserva su salida y no la deshabilites automáticamente. Una
persona con acceso a Windows debe identificar el proceso/trigger que realmente
posee el puerto 8766, acordar la migración y volver a ejecutar el registro una
vez que no quede un segundo lanzador servidor.

### Migración observada: `SMC3_8766_Monitor`

La tarea anterior identificada por el administrador ejecuta
`pythonw.exe tools\monitor_8766.pyw` con `v_jac`, `Interactive/Limited`. Para
esta migración concreta, si la política de ejecución impide invocar los `.ps1`,
se pueden usar los cmdlets siguientes directamente en PowerShell elevado; no
se cambia `ExecutionPolicy` ni se ejecuta el contenido de un script PowerShell.
Primero se toma el respaldo verificable que implementa `snapshot_state`; solo
después se detiene y deshabilita la tarea antigua. Si la tarea no termina o el
puerto sigue ocupado, el bloque se detiene y no registra un segundo listener.

```powershell
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path 'C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0').Path
Set-Location $repo
$python = Join-Path $repo '.venv\Scripts\python.exe'
$pythonw = Join-Path $repo '.venv\Scripts\pythonw.exe'
$entrypoint = Join-Path $repo 'tools\run_ict3_supervisor.py'
$manager = Join-Path $repo 'server_lifecycle.py'
$oldName = 'SMC3_8766_Monitor'
$old = Get-ScheduledTask -TaskName $oldName -TaskPath '\'
$oldAction = @($old.Actions | ForEach-Object {
  "$($_.Execute) $($_.Arguments) $($_.WorkingDirectory)"
}) -join ' '
if ($oldAction -notmatch 'monitor_8766\.pyw') {
  throw "La acción de $oldName cambió; no se aplicó la migración."
}

$backupJson = & $python -c "import json; from server_lifecycle import snapshot_state; print(json.dumps(snapshot_state()))"
if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el respaldo; no se detuvo la tarea.' }
$backup = $backupJson | ConvertFrom-Json
if (-not (Test-Path -LiteralPath (Join-Path $backup.path 'manifest.json'))) {
  throw 'El manifiesto del respaldo no aparece; no se detuvo la tarea.'
}
$backup | Format-List
Get-FileHash -Algorithm SHA256 (Join-Path $backup.path 'manifest.json')

if ($old.State -eq 'Running') {
  Stop-ScheduledTask -TaskName $oldName -TaskPath '\'
}
$deadline = (Get-Date).AddSeconds(30)
do {
  Start-Sleep -Seconds 1
  $old = Get-ScheduledTask -TaskName $oldName -TaskPath '\'
} while ($old.State -eq 'Running' -and (Get-Date) -lt $deadline)
if ($old.State -eq 'Running') { throw 'La tarea sigue ejecutándose; no se forzó su cierre.' }
Disable-ScheduledTask -TaskName $oldName -TaskPath '\' | Out-Null
if ((Get-ScheduledTask -TaskName $oldName -TaskPath '\').Settings.Enabled) {
  throw 'La tarea antigua continúa habilitada; no se registrará otro servidor.'
}
if (Get-NetTCPConnection -LocalPort 8766 -State Listen -ErrorAction SilentlyContinue) {
  throw 'El puerto 8766 sigue ocupado; no se registrará ni iniciará otro listener.'
}

$who = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$action = New-ScheduledTaskAction -Execute $pythonw `
  -Argument ('"{0}"' -f $entrypoint) -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $who
$principal = New-ScheduledTaskPrincipal -UserId $who -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable `
  -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) `
  -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) `
  -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
if (Get-ScheduledTask -TaskName 'ICT3_Server_Supervisor' -TaskPath '\' -ErrorAction SilentlyContinue) {
  throw 'ICT3_Server_Supervisor ya existe; inspecciónala antes de modificarla.'
}
Register-ScheduledTask -TaskName 'ICT3_Server_Supervisor' -Action $action `
  -Trigger $trigger -Principal $principal -Settings $settings `
  -Description 'ICT 3.0 same-user interactive supervisor; MT5 session required.' | Out-Null
$registered = Get-ScheduledTask -TaskName 'ICT3_Server_Supervisor' -TaskPath '\'
$registeredInfo = Get-ScheduledTaskInfo -InputObject $registered
$registered | Select-Object TaskPath,TaskName,State,
  @{Name='Enabled';Expression={$_.Settings.Enabled}},
  @{Name='User';Expression={$_.Principal.UserId}},
  @{Name='LogonType';Expression={$_.Principal.LogonType}},
  @{Name='RunLevel';Expression={$_.Principal.RunLevel}},Actions,Triggers
if (-not $registered.Settings.Enabled -or
    $registered.Principal.UserId -ne $who -or
    [string]$registered.Principal.LogonType -notin @('InteractiveToken', 'Interactive') -or
    [string]$registered.Principal.RunLevel -notin @('LeastPrivilege', 'Limited') -or
    $registered.Actions[0].Execute -ne $pythonw -or
    $registered.Actions[0].WorkingDirectory -ne $repo -or
    $registered.Triggers.Count -ne 1) {
  throw 'La definición real de ICT3_Server_Supervisor no coincide; no la inicies.'
}
Start-ScheduledTask -TaskName 'ICT3_Server_Supervisor' -TaskPath '\'
Start-Sleep -Seconds 3
& $python $manager status
& $python $manager health
Invoke-RestMethod 'http://127.0.0.1:8766/api/health' -TimeoutSec 10
```

La tarea de certificación 08:40 tampoco está registrada según la consulta del
administrador. Si sigue ausente al verificarla, este equivalente directo
preserva los disparadores 02:40/03:40 Guayaquil (08:40 Londres GMT/BST), no
sobrescribe tareas existentes y usa la sesión interactiva del usuario MT5:

```powershell
$certName = 'ICT3_Londres_0840_CERT'
if (Get-ScheduledTask -TaskName $certName -TaskPath '\' -ErrorAction SilentlyContinue) {
  throw "$certName ya existe; no se sobrescribirá."
}
$runner = Join-Path $repo 'tools\london\ejecutar_certificacion_0840.cmd'
if (-not (Test-Path -LiteralPath $runner -PathType Leaf)) { throw "Falta $runner" }
$certTriggers = @(
  New-ScheduledTaskTrigger -Daily -At '02:40'
  New-ScheduledTaskTrigger -Daily -At '03:40'
)
$certAction = New-ScheduledTaskAction -Execute $env:ComSpec `
  -Argument ('/c ""{0}""' -f $runner) -WorkingDirectory $repo
$certSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable `
  -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10) `
  -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $certName -TaskPath '\' -Action $certAction `
  -Trigger $certTriggers -Principal $principal -Settings $certSettings `
  -Description 'ICT 3.0: independent remote certification after London 08:15 cutoff.' | Out-Null
$cert = Get-ScheduledTask -TaskName $certName -TaskPath '\'
$certInfo = Get-ScheduledTaskInfo -InputObject $cert
[pscustomobject]@{
  TaskPath = $cert.TaskPath; TaskName = $cert.TaskName
  State = [string]$cert.State; Enabled = $cert.Settings.Enabled
  User = $cert.Principal.UserId; LogonType = [string]$cert.Principal.LogonType
  RunLevel = [string]$cert.Principal.RunLevel
  Execute = $cert.Actions[0].Execute; Arguments = $cert.Actions[0].Arguments
  WorkingDirectory = $cert.Actions[0].WorkingDirectory
  Triggers = @('02:40 Guayaquil / 08:40 London BST', '03:40 Guayaquil / 08:40 London GMT')
  LastRunTime = $certInfo.LastRunTime.ToString('o')
  LastTaskResult = $certInfo.LastTaskResult
} | ConvertTo-Json -Depth 4
```

Revisa el respaldo antes de la parada y confirma que el listener se libera. Si
la tarea antigua no libera el puerto, detente y conserva el proceso; no uses
`Stop-Process`. Después de iniciar `ICT3_Server_Supervisor`, `status` y `health`
deben confirmar la misma revisión, MT5 real conectado y las invariantes
observacionales. Un fallo detiene la migración y se investiga antes de reiniciar
Windows.

### Cambiar el supervisor existente a Python sin consola

El primer arranque de `ICT3_Server_Supervisor` inició el worker y entregó
`/api/health` 200, pero Scheduler registró `LastTaskResult=3221225786`
(`0xC000013A`) y después el supervisor/worker dejaron de existir. Windows define
ese estado como terminación por Ctrl+C; el emisor no queda identificado. Para
evitar que el supervisor comparta una consola susceptible a ese evento, ahora
la acción de la tarea usa `.venv\Scripts\pythonw.exe`; el worker sigue usando
`.venv\Scripts\python.exe` y escribe a `worker.log`.

Con la tarea legacy ya deshabilitada y el puerto libre, actualiza solo la acción
de `ICT3_Server_Supervisor` así. Se preservan su principal, trigger y settings;
el bloque se detiene si encuentra una definición distinta.

```powershell
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path 'C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0').Path
Set-Location $repo
$python = Join-Path $repo '.venv\Scripts\python.exe'
$pythonw = Join-Path $repo '.venv\Scripts\pythonw.exe'
$entrypoint = Join-Path $repo 'tools\run_ict3_supervisor.py'
$manager = Join-Path $repo 'server_lifecycle.py'
$task = Get-ScheduledTask -TaskName 'ICT3_Server_Supervisor' -TaskPath '\'
$expectedArgs = ('"{0}"' -f $entrypoint)
$legacyArgs = ('"{0}" supervisor' -f $manager)
if ($task.State -eq 'Running' -or -not $task.Settings.Enabled -or
    $task.Actions.Count -ne 1 -or
    $task.Actions[0].Arguments -notin @($expectedArgs, $legacyArgs) -or
    $task.Actions[0].WorkingDirectory -ne $repo -or
    [string]$task.Principal.LogonType -notin @('InteractiveToken', 'Interactive') -or
    [string]$task.Principal.RunLevel -notin @('LeastPrivilege', 'Limited') -or
    $task.Triggers.Count -ne 1 -or
    [string]$task.Triggers[0].CimClass.CimClassName -notmatch 'Logon') {
  throw 'La tarea no coincide con la definición esperada o está ejecutándose; no se modificó.'
}
if ($task.Actions[0].Execute -ne $python -and $task.Actions[0].Execute -ne $pythonw) {
  throw 'La acción no usa Python del entorno del proyecto; no se modificó.'
}
$action = New-ScheduledTaskAction -Execute $pythonw -Argument $expectedArgs -WorkingDirectory $repo
Set-ScheduledTask -TaskName 'ICT3_Server_Supervisor' -TaskPath '\' -Action $action | Out-Null
$task = Get-ScheduledTask -TaskName 'ICT3_Server_Supervisor' -TaskPath '\'
$task | Select-Object TaskName,State,@{Name='Enabled';Expression={$_.Settings.Enabled}},
  @{Name='User';Expression={$_.Principal.UserId}},
  @{Name='LogonType';Expression={$_.Principal.LogonType}},
  @{Name='RunLevel';Expression={$_.Principal.RunLevel}},Actions,Triggers
if ($task.Actions[0].Execute -ne $pythonw) { throw 'No quedó configurado pythonw.exe.' }
if (Get-NetTCPConnection -LocalPort 8766 -State Listen -ErrorAction SilentlyContinue) {
  throw '8766 ya está ocupado; no se inició otra instancia.'
}
Start-ScheduledTask -TaskName 'ICT3_Server_Supervisor' -TaskPath '\'
Start-Sleep -Seconds 5
& $python $manager status
& $python $manager health
Invoke-RestMethod 'http://127.0.0.1:8766/api/health' -TimeoutSec 10
```

La revisión fuente preparada es
`sha256:2bcc533b59d1f03acf8371a87a754f227141349fe144b89be771f928870ebc02`.
Reiniciar Windows sigue pendiente hasta que el control IPC responda, `health`
confirme MT5 y la revisión coincida.

Después del registro, confirma el estado habilitado, cuenta, tipo de inicio de
sesión, nivel de privilegio, acción, argumentos, directorio y política de
reintentos que imprime el script. Tras reiniciar Windows, `status` debe
identificar la revisión desplegada y `health` debe confirmar MT5. Luego ejecuta
`restart` una vez para verificar el ciclo de aplicación sin otro reinicio del
equipo.

## Estado y recuperación

- Los archivos originales de `data/`, el grafo y la configuración se conservan.
- El supervisor copia los archivos de estado antes del reinicio; no copia
  `data/cuenta.json` ni publica datos de mercado.
- El motor decide si el radar restaurado sigue vigente. Datos restaurados quedan
  stale hasta refrescarse con cierres M15 válidos; ningún caso expirado se
  reactiva.
- Si MT5 todavía no responde tras el inicio de sesión, el servidor informa
  `health` como no saludable y registra el fallo. Los reinicios automáticos son
  limitados; no se crea un bucle de reinicios.
- Un puerto 8766 ocupado por otro proceso produce conflicto y se conserva ese
  proceso. El administrador no puede terminar procesos ajenos.
- Los registros se mantienen localmente bajo `data/server-lifecycle/`; esa
  ruta está excluida de Git.

## Verificación tras inicio o actualización

```powershell
.venv\Scripts\python.exe server_lifecycle.py status
.venv\Scripts\python.exe server_lifecycle.py health
Invoke-RestMethod 'http://127.0.0.1:8766/api/health' -TimeoutSec 10
Invoke-RestMethod 'http://127.0.0.1:8766/api/market-universe' -TimeoutSec 10
Invoke-RestMethod 'http://127.0.0.1:8766/api/watchlist' -TimeoutSec 10
Invoke-RestMethod 'http://127.0.0.1:8766/api/graph' -TimeoutSec 10
```

Comprueba que `/api/health` y `status` coincidan en la huella de fuente, ruta
del repositorio y PID; que el universo dinámico corresponda al catálogo del
servidor; que MT5 esté conectado; y que se conserve `entry_authorized=false`.
Tras un primer inicio, permite un cierre M15 para validar el radar recién
calculado. Los replays no sustituyen esa evidencia en vivo.

## Validación que requiere la computadora real

La sesión de desarrollo no puede registrar la tarea de Windows ni controlar el
listener actual. Por eso no se afirma que el supervisor esté instalado, que el
reinicio inicial haya ocurrido ni que el nuevo servidor esté activo. El paso
manual de reiniciar la computadora se solicita solo después de instalar y
verificar `ICT3_Server_Supervisor`. El siguiente test de `restart` debe ocurrir
después del primer arranque automático y debe verificar revisión, MT5, grafo,
estado restaurado y ausencia de proceso duplicado.
