# Cola técnica continua de ICT 3.0

Actualizada: 2026-12-01 (America/Guayaquil). Esta cola es el registro
persistente de dependencias, criterios de aceptación y evidencias. Mantenerla
actualizada después de cada reparación; una validación histórica o simulada no
cuenta como evidencia de producción.

Evidencia heredada: 176 pruebas pasaron en cuatro grupos separados (31 monitor,
46 replay/tiempo, 72 Londres y 27 rutas/alertas). Los grupos pueden solaparse;
no se presentan como una sola suite ni incluyen los casos que no iniciaron.

Estados permitidos: `RESOLVED`, `IN_PROGRESS`,
`PENDING_SCHEDULED_VALIDATION`, `BLOCKED_EXTERNAL` y `FAILED`.

## Dependencias y tareas

| ID | Owner | Dependencia | Tarea / aceptación | Evidencia actual | Estado |
|---|---|---|---|---|---|
| SYS-01 | server_graph_docs | - | Servidor local disponible en `127.0.0.1:8766`; tablero y API responden sin exponerse a otra interfaz de red; verificar latencia de respuesta. | Revalidación tras migración: supervisor/worker escribieron `RUNNING` el 2026-12-01 18:50Z y `/api/health` respondió HTTP 200 hasta 18:52Z, MT5 `CONNECTED`, catálogo 33, revisión `sha256:1d947141e386bed953d47b8e4ea0d7fc8be5ef072f14c5ba0089d57ce4a7bcb6`, invariantes observacionales. Después ambos PID quedaron stale y el puerto cerrado. Scheduler reporta `0xC000013A` en supervisor. Cambio a `pythonw.exe` preparado y probado por regresión; reinicio supervisado con esa acción todavía pendiente. | El usuario cambio la accion a pythonw.exe; el segundo status fue SUPERVISOR_OFFLINE/NO_STATUS_RECORD, sin listener. Segundo intento: LastTaskResult=2; no basta para inferir archivo faltante. El executor no puede consultar CIM ni leer los logs con ACL privada. Se creo tools/run_ict3_supervisor.py para registrar el arranque y resultado antes/despues de server_lifecycle.main. | IN_PROGRESS |
| SYS-02 | server_graph_docs | SYS-01 | La API presenta la regla ejecutable y el grafo de conocimiento sin autorizar órdenes. | `/api/graph`: `ICT3-CONT-v1`, runtime `ict3_rules.decision_trace`, `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`. | RESOLVED |
| SYS-03 | server_graph_docs | SYS-02 | Graphify representa el código actual y muestra frescura CURRENT. | Recheck `/api/graph` HTTP 200: CURRENT, 1,196 nodos, 2,963 enlaces; `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`. | RESOLVED |
| EVT-01 | monitor_events | SYS-02 | Cada cierre M15 relee el catálogo y descubre el universo completo; admite solo eventos vivos con ruptura aceptada, POI causal y sin invalidación/expiración. | Suite de monitor y carga dinámica: 31 pruebas; auditados 67 símbolos MT5. Vivo: `/api/poi-universe` 33 símbolos, `/api/market-universe` 27 (26 FX + US30; 6 del universo POI no aparecen en universo intradía). EURUSD M15: quote de edad ~1 s, offset bróker +7200 s, 550 filas; ICT3 feed: 4 eventos, uno esperando confirmación; todos en modo observación. `/api/watchlist` devuelve 3 escenarios sin `instrument_universe`/`state_persistence`. El proceso servido es código antiguo; monitor integrado nuevo no está activo. | BLOCKED_EXTERNAL |
| POI-01 | publisher_scheduler | EVT-01 | Conservar identidad y lifecycle de POI primario/secundario sin elevar candidatos `not_linked`; compacto <32 MB con referencias verificables. | Regresión de Londres: 72 PASS. Snapshot 2026-12-01 reproducido en memoria: 132 POI, 0 inválidos, salida contrafactual 26,354,911 bytes; 203 hashes históricos intactos. | RESOLVED |
| OPS-01 | monitor_events + owner del servidor | EVT-01 | Reinicio restaura radar/checkpoints como stale, sin duplicar avisos ni revivir vencidos; estado vigente posterior al reinicio se confirma por API. | `data/ict3-monitor-state.json`: radar cutoff 2026-11-24 08:15 UTC, broker offset 0 s, 33 claves de símbolo, 1 escenario, 0 checkpoints: estado antiguo/stale, no una monitorización actual. Los respaldos que incorporaban temporalidades inferiores se retiraron en la migración M15. El loader rechaza estado obsoleto antes de sobrescribir. `/api/watchlist` del proceso viejo devuelve 3 escenarios, sin campos nuevos. El reinicio vivo fue bloqueado por revisión automática; no afirmar monitor activo ni recuperación live. | BLOCKED_EXTERNAL |
| OPS-02 | server_graph_docs + dueño/admin de Windows | SYS-01 | Tareas de inicio/producción habilitadas; permisos y consumo reproducibles, sin procesos duplicados. | Salida del usuario 2026-12-01: productores `ICT3_Londres_0815_BST` y `_GMT` existen, Enabled/Ready, usuario `v_jac`, Interactive/Limited. `ICT3_Londres_0840_CERT` y `ICT3_Server_Supervisor` no existen. No se confirmaron horas exactas ni último/próximo resultado. La invocación de ambos scripts fue bloqueada por la política de ejecución; se conserva sin cambios. | BLOCKED_EXTERNAL |
| OPS-03 | server_graph_docs + dueño/admin de Windows | SYS-01 | Diagnosticar escucha y reinicio sin matar un proceso ambiguo. | `SMC3_8766_Monitor` quedó Disabled. `ICT3_Server_Supervisor` quedó Enabled/Ready, usuario `v_jac`, Interactive/Limited; último resultado decimal `3221225786` (`0xC000013A`), última corrida 13:50:13 GYE. Microsoft define el código como `STATUS_CONTROL_C_EXIT` (terminación por Ctrl+C); no se identifica el emisor. El worker arrancó con health HTTP 200 y MT5 conectado, pero luego supervisor/worker terminaron sin cierre registrado. Fuente actual nueva: `sha256:2bcc533b59d1f03acf8371a87a754f227141349fe144b89be771f928870ebc02`. Está preparado cambiar solo la acción de tarea a Pythonw y revalidar. | La accion se cambio a pythonw.exe; segundo intento sin listener ni status. PowerShell 5.1 muestra Interactive/Limited, no InteractiveToken/LeastPrivilege; alias corregidos. Segundo LastTaskResult=2; evento/logs no accesibles en el executor por restricciones CIM/ACL. La accion directa a server_lifecycle.py se reemplazo en el registro por un entrypoint fijo con log propio; aplicar y validar bajo la cuenta Windows v_jac. | IN_PROGRESS |
| LIFE-01 | root + lifecycle_install_docs + lifecycle_supervisor | OPS-03 | Supervisor independiente por usuario, CLI allowlist, named pipe con DACL/HMAC, apagado controlado, propiedad verificada y recuperación acotada. | Implementados `server_lifecycle.py`, `smc.py --managed`, health read-only, acceso IPC limitado y registro AtLogOn con preflight que bloquea lanzadores legacy habilitados. Regresión conjunta: 106 PASS, 1 SKIP, exit 0; parser PowerShell/docs 0 errores. El SKIP prueba la conexión real al named pipe, WinError 5 en sandbox. La tarea legacy `SMC3_8766_Monitor` sigue activa y arranca al iniciar sesión; el usuario aún no ha ejecutado la migración respaldada. La política de scripts no se modificó. | Regresion conjunta previa 106 PASS/1 SKIP; suite dirigida actual 26 PASS/1 SKIP. Se agrego prueba de registro de error al arranque windowless; alias PowerShell corregidos. Entry point fijo registra inicio/salida y usa fallback localappdata. Regresion final: 44 PASS/1 SKIP; parser PowerShell 2 scripts OK. Arranque supervisado aun no verificado; el SKIP de named pipe requiere sesion Windows autorizada. | IN_PROGRESS |
| OPS-04 | mt5_replay | SYS-01 | Ejecutar pruebas persistentes con cleanup exacto sin debilitar aserciones. | Causa del WinError 5: el runner administrado niega traversar/eliminar carpetas temporales con ACL restrictiva y limpieza recursiva. `conftest.py` crea directorios únicos con ACL heredada y limpia archivos read-only de Git antes de borrar. `TEMP/TMP` raíz conserva permiso Modify/Full. Suite focalizada: 73 PASS, 1 SKIP; el fallo es del aislamiento del test en esta sesión, no evidencia de permisos del servidor. | RESOLVED |
| OPS-05 | monitor_events | OPS-01 | Rechazar checkpoints/radares con epoch inválido sin sobrescribir estado existente. | `radar_cutoff=10` se aceptaba incorrectamente; el loader exige rango epoch/frescura y conserva el archivo. 30 pruebas del monitor/confirmación/motor pasaron. | RESOLVED |
| VAL-01 | mt5_replay | EVT-01 | Replays cubren aceptación/rechazo M15, retest, invalidación/expiración, datos faltantes, missed-candle cronológico, identidad POI y reloj DST/broker. | Suite de regresión previa: 132 PASS, 1 SKIP, 1 warning. Recuperación de cierres M15 en motor productivo: se consume desde checkpoint ascendente, en lotes de 4, con as-of por cierre real; si MT5 está stale o la historia ya no cubre el checkpoint, pausa sin avanzar. Targeted: 23 PASS. Resultados controlados/históricos, no evidencia live. | RESOLVED |
| NOT-01 | notification_recovery + owner del servidor | EVT-01, OPS-04 | Aviso significativo se entrega una vez, sobrevive reinicio y no se reconstruye desde historia al arrancar. | `avisos-motor.json` usa ledger v2: pending se persiste antes del transporte, se reintenta solo con cotización/cierre frescos, pasa a delivered solo tras éxito, caduca a 15 min y conserva mapa legacy; historial corrupto falla cerrado sin sobrescribir. `test_market_notices.py test_setup_alerts.py`: 16 PASS y suite integrada: 106 PASS. La entrega visual real de Windows queda pendiente de activar el supervisor. Existe una ventana de crash entre mostrar el toast y persistir `delivered`; en ese caso podría repetirse el aviso. | IN_PROGRESS |
| PUB-01 | publisher_scheduler | VAL-01, OPS-02 | Próximo snapshot London genuino: cutoff/origen/velas/cobertura/PASS/manifest/checksums correctos. | 08:15 cutoff, 08:20 producer, publicar/verificar antes de 08:40 y consumidor a 08:40. Los snapshots disponibles 2026-11-24/11-30/12-01 son `MANUAL_RECOVERY`; no califican como producción. El paquete local 12-01 FAIL sigue intacto. | PENDING_SCHEDULED_VALIDATION |
| PUB-02 | publisher_scheduler | PUB-01 | Publicación real GitHub y `latest.json` coinciden; consumer abre evidencia con timestamps. | Lectura independiente de GitHub el 2026-12-01: `main/reports/ict3_london/latest.json` referencia el 2026-11-24, `VALIDATED/PASS`, 202 archivos verificados, commit `ea5f83e7d5f1c1c7d370e813a34a92e7225a1992`; los snapshots posteriores disponibles son `MANUAL_RECOVERY` y no se promueven. La próxima actualización elegible depende del snapshot genuino programado. | PENDING_SCHEDULED_VALIDATION |
| PUB-03 | server_graph_docs + dueño/admin de Windows | SYS-01 | Productor 08:20 habilitado y certificador 08:40 registrado/verificado con GMT/BST; el reporte 07:45 queda intacto. | El usuario confirma las tareas BST/GMT habilitadas, Ready, `v_jac`, Interactive/Limited; `ICT3_Londres_0840_CERT` falta. No se han confirmado horas, resultados ni el disparador 07:45. La tarea activa SMC3 está identificada y no será alterada por el registro del certificador. El script certificador no ejecutó porque PowerShell bloqueó scripts según su política efectiva. No se alteró ninguna tarea. | BLOCKED_EXTERNAL |
| WIN-01 | server_graph_docs + dueño del reporte | PUB-03 | Identificar la tarea Windows que dispara el reporte independiente 07:45 Ecuador y verificar fecha/estado sin modificarla. | Consulta aportada por el usuario buscó tareas con trigger `T07:45` y acciones del servidor; no devolvió tarea 07:45. Esto no acredita que el reporte exista como tarea Windows ni descarta un scheduler externo. No se modificó. | BLOCKED_EXTERNAL |
| WIN-02 | publisher_scheduler + dueño/admin de Windows | PUB-03 | Ejecutar el test aislado de push en un contexto Windows compatible y verificar el uso real de Git sin exponer credenciales. | El paquete Git del runtime sí incluye `usr\bin\sh.exe`, aunque no está en PATH. El test local falla al crear el signal pipe del shell de hook (`Win32 error 5`); esto señala restricción de creación de proceso/pipe del entorno de prueba, no un archivo ausente. `publish_london.py` invoca directamente `git.exe`; no se confirmó el resultado de un push productivo. | BLOCKED_EXTERNAL |
| PUB-04 | publisher_scheduler | PUB-03 | Publicar código revisado en rama y verificar SHA remotamente. | GitHub confirma repositorio público y permisos `push/admin`; el commit `main` observado es `a37ab27495892406bf37faf10a2eed87dc1a8504`. Intento de crear rama de integración fue rechazado por el control automático: `MCP tool call requires approval, but approval policy is never`. No se creó rama/commit ni se cambió `latest.json`. El diff local mezcla 181 rutas modificadas/nuevas, incluidas salidas de replay y snapshots, por lo que requiere publicación revisada en rama, nunca volcado indiscriminado a `main`. | BLOCKED_EXTERNAL |

## Bitácora de avances — 2026-12-01

### Avances verificados

- La tarea heredada `SMC3_8766_Monitor` quedó deshabilitada y `ICT3_Server_Supervisor` quedó habilitada bajo `v_jac`, inicio interactivo y privilegio limitado.
- En el primer arranque supervisado, el servidor respondió `/api/health` con HTTP 200, conexión MT5 `CONNECTED`, catálogo de 33 símbolos e invariantes `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`. Esa evidencia fue temporal: el supervisor y el worker terminaron después y el puerto 8766 quedó cerrado.
- El primer resultado de tarea `3221225786` (`0xC000013A`) corresponde a `STATUS_CONTROL_C_EXIT`; no identifica quién interrumpió el proceso. Tras cambiar la acción a `pythonw.exe`, la siguiente ejecución terminó con resultado `2`, sin evidencia suficiente para atribuirlo a una ruta inexistente o a un error de la aplicación.
- Se corrigieron las comparaciones de nivel de tarea para aceptar los valores de Windows PowerShell 5.1 (`Interactive`/`Limited`) y sus alias (`InteractiveToken`/`LeastPrivilege`).
- Se añadió `tools/run_ict3_supervisor.py`: fija la operación `supervisor`, registra inicio y salida en `data/server-lifecycle/supervisor-entry.log` y usa un log alternativo bajo `%LOCALAPPDATA%` si no puede escribir en la carpeta privada del repositorio.
- `tools/register_ict3_supervisor.ps1` ahora puede actualizar únicamente la acción directa conocida si la tarea está detenida, el listener 8766 está ausente y la tarea anterior está deshabilitada. Rechaza configuraciones distintas.
- Regresión dirigida final: **44 aprobadas, 1 omitida**. La omitida requiere conexión real al named pipe de Windows y devolvió WinError 5 en el entorno de pruebas. El análisis sintáctico de los dos scripts PowerShell terminó sin errores.

### Pendiente para cerrar el bloqueo de arranque

- Aplicar a `ICT3_Server_Supervisor` la acción `pythonw.exe` con argumento único `tools\run_ict3_supervisor.py` desde la sesión Windows de `v_jac`. El entorno de ejecución de este agente no tiene acceso CIM al Programador de tareas ni lectura de los logs protegidos, por lo que no puede cambiar la tarea del equipo directamente.
- Iniciar esa tarea y confirmar en los logs `entry_started`, el arranque del supervisor, estado `RUNNING`, un único listener en `127.0.0.1:8766`, `/api/health` actual con MT5 conectado y la revisión esperada del código. No se contará el arranque como resuelto sin esa evidencia.
- Después del arranque, validar endpoints del monitor, descubrimiento del universo y feed de eventos, recuperación de radar/checkpoints, deduplicación de avisos, grafo y persistencia al reiniciar.
- Registrar y verificar la tarea de certificación 08:40 sin tocar los productores 08:15 ni la tarea independiente 07:45. La certificación del próximo snapshot real de Londres sigue `PENDING_SCHEDULED_VALIDATION`; no es un bloqueo de implementación.
- Mantener publicación GitHub y coherencia remota de `latest.json` pendientes mientras no haya autorización de escritura y verificación independiente del commit.

**Estado actual:** el nuevo punto de entrada está implementado y probado; su activación en el Programador de tareas y la validación del servicio real siguen `IN_PROGRESS`. No declarar `IMPLEMENTATION COMPLETE` ni certificación de producción hasta cerrar esas evidencias.

## Reglas para avanzar

- Trabajar en tareas independientes aunque una validación dependa de la próxima
  sesión de mercado.
- Cada cambio debe registrar causa raíz, archivos, comando, resultado y
  evidencia. Si una prueba falla, conservar la primera traza útil y marcar
  `FAILED` hasta corregir y repetirla.
- El servidor local es de observación. Mantener `OBSERVE_ONLY_NO_ORDER` y
  `entry_authorized = false`; ninguna tarea de esta cola puede enviar,
  modificar o cancelar órdenes.
- No cambiar reglas ICT ni aceptar ausencia de datos como un caso vacío válido.
- La ventana programada de Londres usa `Europe/London` para respetar DST; las
  horas de reportes al usuario se expresan en `America/Guayaquil`.

## Verificación rápida del estado local

Desde la raíz `SMC3.0`:

```powershell
Invoke-WebRequest http://127.0.0.1:8766/ -TimeoutSec 3
Invoke-RestMethod http://127.0.0.1:8766/api/graph -TimeoutSec 3
.venv\Scripts\graphify.exe update .
```

La respuesta viva confirma disponibilidad del servicio en ese momento, no
conectividad MT5 ni una certificación de sesión de producción.

## Procedimiento PowerShell elevado — solo verificación

La cuenta actual no pertenece a Administradores. La verificación completa debe
ejecutarse en PowerShell **abierto como administrador** por el dueño de Windows.
El bloque siguiente es de solo lectura: no registra, elimina, detiene ni cambia
ninguna tarea o proceso. Imprime únicamente tareas ICT3/SMC, tareas que apuntan
al directorio del proyecto y tareas con disparo a las 07:45; no imprime otros
argumentos de procesos.

```powershell
$ErrorActionPreference = 'Stop'
$principal = [Security.Principal.WindowsPrincipal]::new(
  [Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
  throw 'Abre PowerShell como administrador y vuelve a ejecutar la verificación. No se hizo ningún cambio.'
}

$repo = (Resolve-Path 'C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0').Path
$expected = @('ICT3_Londres_0815_BST','ICT3_Londres_0815_GMT','ICT3_Londres_0840_CERT')
Get-Service -Name Schedule | Select-Object Name,Status,StartType

$all = @(Get-ScheduledTask)
$rows = foreach ($task in $all) {
  $times = @($task.Triggers | ForEach-Object { $_.StartBoundary } | Where-Object { $_ })
  $actions = @($task.Actions | ForEach-Object { "$($_.Execute) $($_.Arguments)" })
  $projectTask = ($task.TaskName -in $expected) -or
    (($actions -join ' ') -match [regex]::Escape($repo)) -or
    (($actions -join ' ') -match 'monitor_8766|smc\.py\s+serve')
  $report745 = $times -match 'T07:45(:[0-5]\d)?'
  if (-not $projectTask -and -not $report745) { continue }
  $info = $null
  try { $info = Get-ScheduledTaskInfo -InputObject $task } catch { }
  [pscustomobject]@{
    TaskPath = $task.TaskPath; TaskName = $task.TaskName
    ProjectAction = [bool]$projectTask
    State = [string]$task.State; Enabled = $task.Settings.Enabled
    TriggersLocal = ($times -join ', '); Principal = $task.Principal.LogonType
    RunLevel = $task.Principal.RunLevel
    LastRun = if ($info) { $info.LastRunTime.ToString('o') } else { 'UNAVAILABLE' }
    NextRun = if ($info) { $info.NextRunTime.ToString('o') } else { 'UNAVAILABLE' }
    LastResult = if ($info) { $info.LastTaskResult } else { 'UNAVAILABLE' }
  }
}
$rows | Sort-Object TaskPath,TaskName | Format-Table -AutoSize
foreach ($name in $expected) {
  if (-not ($all | Where-Object TaskName -eq $name)) {
    Write-Warning "Expected task is not registered: $name"
  }
}

Write-Output '--- 8766 listener (observation only) ---'
$listenerLines = @(netstat.exe -ano -p tcp | Select-String ':8766\s+.*LISTENING\s+(\d+)')
$listenerLines | ForEach-Object { $_.Line }
foreach ($line in $listenerLines) {
  if ($line.Line -match 'LISTENING\s+(\d+)$') {
    Get-Process -Id ([int]$Matches[1]) -ErrorAction SilentlyContinue |
      Select-Object Id,ProcessName,Path,StartTime,Responding
  }
}

Write-Output '--- TEMP/TMP ACL (read only) ---'
Get-Item Env:TEMP,Env:TMP | Select-Object Name,Value
icacls.exe $env:TEMP
Write-Output '--- Git shell availability ---'
$gitExe = (Get-Command git.exe -ErrorAction Stop).Source
$gitRoot = Split-Path (Split-Path $gitExe -Parent) -Parent
[pscustomobject]@{
  GitAvailable = $true
  ShOnPath = [bool](Get-Command sh.exe -ErrorAction SilentlyContinue)
  ShBundledWithGit = Test-Path -LiteralPath (Join-Path $gitRoot 'usr\bin\sh.exe')
}
```

### Secuencia única del dueño/admin de Windows

1. Abre PowerShell como administrador en la máquina del servidor y ejecuta el
   bloque anterior. Guarda la salida con fecha/hora. Comprueba que los dos
   productores existentes siguen habilitados y en 02:20/03:20 Guayaquil; anota
   el resultado real de última/próxima ejecución. El servicio `Schedule`
   `RUNNING` por sí solo no prueba que la tarea se ejecutó.
2. Busca el reporte independiente de 07:45 en esa salida. Si no aparece o no se
   puede identificar inequívocamente, no lo cambies: deja el registro
   `BLOCKED_EXTERNAL` y pide a su dueño el nombre exacto. El reporte 07:45 no
   se ha verificado en esta sesión.
3. Solo si la lectura elevada confirma que `ICT3_Londres_0840_CERT` falta, y no
   existe un duplicado, ejecuta una vez
   `tools\london\registrar_certificacion_0840.ps1`. Después vuelve a consultar
   esa tarea y verifica 02:40/03:40 Guayaquil, estado Enabled, runner correcto,
   última/próxima ejecución y resultado. No vuelvas a registrar los
   productores 08:15.
4. No reinicies el listener hasta que la salida identifique exactamente una
   tarea activa cuyo `ProjectAction` corresponde al servidor 8766. Entonces
   usa Task Scheduler con esa ruta/nombre exactos para detener e iniciar esa
   tarea; nunca mates un PID por número. Verifica que quede un solo listener en
   `127.0.0.1:8766`, que `/api/graph` y `/api/watchlist` respondan, que el
   monitor recupere checkpoints/casos y que no repita avisos.
5. Conserva `OBSERVE_ONLY_NO_ORDER`; el procedimiento no envía, modifica ni
   cancela órdenes. La cuenta actual no es administradora, así que ninguno de
   estos pasos externos se ejecutó aquí.

### Revisión del arranque de las 14:18 Ecuador

- Verificación de solo lectura: la tarea nueva está habilitada y ya apunta a `pythonw.exe` con `tools\run_ict3_supervisor.py`; la tarea heredada sigue deshabilitada. Última ejecución registrada: 1 de diciembre, 14:18:53 Ecuador, resultado 1. La API en 127.0.0.1:8766 rechazó la conexión en esta revisión.
- El registro alternativo confirma `entry_started` a las 14:18:59 y `entry_returned` con código 1 a las 14:19:13. Windows sí cargó el archivo; volver a registrar la misma acción no explica la salida. No se pudo leer el error interno del registro privado desde esta sesión. No se reinició ni se cambió ninguna tarea.
- Siguiente diagnóstico: obtener la excepción de arranque o primera traza del supervisor y el worker desde una sesión con acceso al registro. Solo después, corregir la causa observada y validar que un único proceso siga respondiendo y que MT5 se mantenga conectado. SYS-01, OPS-03 y LIFE-01 siguen IN_PROGRESS.

### Reparación del arranque automático, 14:31 Ecuador

- El autoarranque existente es al iniciar sesión de Windows como v_jac; hay tres reintentos cada minuto, no se permiten instancias duplicadas y la tarea heredada sigue deshabilitada.
- Se localizó un fallo por reescritura recursiva de permisos en archivos de un respaldo antiguo y, después, permisos vacíos en cuatro archivos operativos. El supervisor ahora protege directamente su carpeta y clave sin recorrer respaldos; se restauraron permisos privados únicamente a cuatro archivos de operación. No se alteró el respaldo ni se agregaron usuarios.
- Pasaron 22 pruebas dirigidas (una prueba de pipe no ejecutada en ese grupo). La tarea existente quedó Running, un único listener en 127.0.0.1:8766, salud HEALTHY, MT5 CONNECTED, 33 instrumentos, solo observación. MT5 se abrió y verificó de manera independiente antes del arranque supervisado. Aún no se ha probado un ciclo completo con Windows recién reiniciado y MT5 inicialmente cerrado.

### Certificación de Londres del 2 de diciembre de 2026

- Londres +15: Windows registró la tarea GMT a las 08:20:01 UTC, con código de salida 0. Su registro de producción capturó las velas del corte 08:15 UTC (03:15 Ecuador), validó PASS a las 08:26:42 UTC con 33/33 instrumentos, publicó el commit b2b13245e5549cd87bdb630074323d5cd7a405e2 y verificó 203 archivos a las 08:27:23 UTC. El índice remoto se verificó a las 08:27:29 UTC sin cambiar su corte.
- El lector de las 08:40 UTC completó su ejecución, citó el mismo commit y registró el informe. La recuperación manual del 1 de diciembre sigue siendo una ejecución distinta.
- Londres +30: Windows registró la tarea GMT a las 08:35:01 UTC, con código 0. Captura 08:35:02 UTC, validación local PASS a las 08:40:46 UTC, 33/33, sin símbolos obsoletos ni ausentes. La rutina no publicó el +30 en GitHub ni movió el índice del +15.
- Se utilizaron los resultados del Programador y los registros de captura, publicación y lectura. El historial operativo de eventos de Windows está deshabilitado. Queda por verificar aparte el replay ordenado del monitor EUR/USD; la cobertura de un snapshot no demuestra que su checkpoint se recuperó.

### Inicio de la especificación maestra, 2 de diciembre de 2026

- Guardados MASTER_SPEC, 16 sub-SPEC, dependencias, matriz de aceptación, índice de evidencia y cola en docs/specs/ict3_master. Se separan aprobación de pruebas, integración y certificación real.
- Primera auditoría: servidor y MT5 activos, 33 instrumentos y ningún permiso de órdenes. El comando canónico de estado no reconoce correctamente la identidad del proceso de Windows. Nueva York quedó esperando una consulta Git previa a la primera lectura del corte. EUR/USD tiene velas históricas en MT5, pero fuera de la ventana habitual del monitor.
- Los cuatro frentes trabajan en paralelo sin modificar producción. Revisión de Notion encontró tres informes existentes; incluyen mapas de niveles, no prueba de gráficos OHLC completos ni de publicación autónoma.

### Integración de la demo adicional · 2 de diciembre de 2026

- A, B, C y D trabajaron como agentes de Codex con responsabilidad exclusiva por archivo. D ocupó el cupo liberado por C. Integración consolidó las SUB-SPEC 01–16 existentes y reconcilió SYS-01/02, LIFE-01, EVT-01, OPS-01/02/03/05, POI-01, VAL-01, PUB-01/02/03/04 y NOT-01 por ID. Hermes permaneció fuera de la ejecución.
- La identidad privada y el servidor de la demo activa coinciden con el perfil dedicado del monitor. El diario histórico corroboró una demo anterior distinta. A las 10:08 Ecuador el adaptador de la demo activa obtuvo M15 y ticks frescos para 31/33 símbolos. UKOUSD y USOUSD quedaron sin equivalencia verificada. La lectura nativa del historial de operaciones respondió. El diario persistido de la demo nueva aún no existe.
- El motor existente resuelve símbolos en el bróker y fija la identidad para el perfil D1/H4/H1/M15. El diario local rechaza caché de otra cuenta y la interfaz omite el login. La publicación canónica usa el mismo perfil durante la captura y registra procedencia. El perfil dedicado queda fuera del puntero canónico. El snapshot programado de Londres sigue referenciado por el remoto.
- Pasaron 404 pruebas en tres grupos y se omitieron dos. Revisar [matriz de aceptación](../specs/ict3_master/ACCEPTANCE_MATRIX.md) e [índice de evidencia](../specs/ict3_master/EVIDENCE_INDEX.md) para distinguir la lectura nativa, las pruebas aisladas y la producción. Se observaron `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false` en el servidor existente.
- El checkout local tenía cambios previos y se usó coordinación por archivo. Quedan abiertos el reinicio controlado con el código revisado, la recuperación del checkpoint anterior con su propio feed, la cobertura completa y la entrega de evidencia dedicada hasta Notion y revisión de resultados.

### Reinicio controlado y primer diario de la demo · 2 de diciembre de 2026

- SYS-01, LIFE-01, OPS-01 y OPS-03. El primer intento revirtió por tiempo de espera de salud. El segundo pasó 33 pruebas, cerró el proceso anterior con código 0 y dejó la revisión `03891dbe` activa a las 10:19 Ecuador. Se verificó un solo listener de bucle local. El canal de control aún devuelve WinError 233 al cliente después de ejecutar la operación; el registro del supervisor y la API confirmaron el resultado.
- EVT-01, OPS-01 y NOT-01. La comparación con el respaldo privado confirmó 28 checkpoints retenidos, tres escenarios recuperados, cero IDs duplicados y el registro de avisos de apertura idéntico. La verificación no observó una entrega nueva del motor.
- ICT3-16. El endpoint local sincronizó cinco registros de historial y dos posiciones cerradas en el diario de la demo nueva. Se verificaron la identidad privada y la lectura posterior sin login. El diario y estado anteriores y las configuraciones conservaron sus huellas. Se mantuvieron `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`.

### Canal de control y petróleo · 2026-12-02

El WinError 233 se reprodujo después de enviar una solicitud autenticada. Una prueba del mismo canal mostró que el servidor desconectaba inmediatamente después de escribir la respuesta. Se añadió FlushFileBuffers antes de desconectar y la prueba aislada leyó la respuesta correctamente. Pasaron 19 pruebas de ciclo de vida y una se omitió. La activación del supervisor existente requiere un reinicio de su tarea, aún pendiente de comprobar en vivo.

En el catálogo de la demo activa se buscaron UKOUSD y USOUSD, y nombres o descripciones de Brent, WTI, crude, oil, XBR y XTI. Las coincidencias fueron fondos, acciones o notas financieras. Ninguna acreditó un contrato continuo equivalente con metadatos e histórico del producto. Ambos símbolos siguen indisponibles. Se conservaron OBSERVE_ONLY_NO_ORDER y entry_authorized=false.

### Ciclo semanal y escritorio · 2026-12-05

Se instaló el acceso directo y la tarea `ICT3_Weekend_Reconcile` en Windows 11 con la cuenta interactiva limitada. La tarea registra viernes 15:00 y lunes 00:00 Ecuador, con reconciliación al iniciar sesión, desbloquear y reanudar. Tras un WinError 233 inicial, se respaldó el estado, se cerró el worker anterior de la demo y la ejecución de las 09:43 EC verificó el puerto libre con código 0 y causa `WEEKEND_SCHEDULED_SHUTDOWN`. La tarea de inicio respetó el descanso. Tras corregir el arranque con la ACL protegida existente, el acceso directo abrió el panel real a las 09:48 EC bajo excepción manual. La comparación confirmó 31 checkpoints conservados de 31. Quedan por observar el ciclo por calendario, la suspensión y reinicio reales y Windows 10. [Ciclo semanal y aplicación de escritorio](VALIDACION_CICLO_SEMANAL.md).
