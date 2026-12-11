# Grafo fuente de memoria y trazabilidad IA

Este archivo es la relación documental compacta que deben conservar los
agentes. El índice generado de Graphify es local y reproducible; un resultado
antiguo no demuestra que el grafo siga actualizado.

```mermaid
flowchart LR
  Agents["Codex · VS Code · otros agentes"]
  Rules["AGENTS.md + CONTRATO_MEMORIA_IA.md"]
  Engram["Engram Cloud"]
  Source["AI_MEMORY_GRAPH.md"]
  Graphify["graphify-out/graph.json"]
  Log["docs/ict3/BITACORA_IA.md"]
  Evidence["Código · tests · datasets · registros"]
  Validation["VALIDATION-20261207"]
  PullRequest["PR #2\n108ce21"]
  ICT2["motor_smc/fuentes/ict2 @ f453bf2"]
  Canonical["docs/specs/ict3_master/"]
  M15["Perfil D1/H4/H1/M15"]
  Weekly["Informes semanales documentales"]
  London["Snapshot Londres 08:15"]
  LondonTasks["Tareas Windows BST/GMT"]
  LondonAudit["Auditoría snapshot 2026-12-08"]
  HistoryArchive["Archivo histórico MT5/Dukascopy 2 años"]
  LondonReplay["Replay Londres 2026-12-07"]

  Agents -->|lee| Rules
  Agents -->|busca y guarda handoff| Engram
  Agents -->|verifica afirmaciones contra| Evidence
  Agents -->|actualiza| Source
  Agents -->|registra cierre| Log
  Validation -->|registra evidencia| Log
  Validation -->|contrasta| Evidence
  Validation -->|ejecuta suites con| ICT2
  PullRequest -->|integrable sin conflictos hacia| Validation
  PullRequest -->|sin checks remotos registrados| Evidence
  Source -->|update cuando esté permitido| Graphify
  Canonical -->|describe| M15
  Canonical -->|cita| Evidence
  Weekly -->|resume sin alterar fuentes| Log
  Weekly -.->|estado de automatización debe verificarse| Evidence
  LondonTasks -->|ejecutan| London
  London -->|valida y publica solo tras aprobar| Evidence
  LondonAudit -->|registra cobertura y estado de entrega| Log
  LondonAudit -->|contrasta manifest, hashes y feed| Evidence
  HistoryArchive -->|conserva velas con proveedor y reloj explícitos| Evidence
  LondonReplay -->|reconstrucción validada sin publicar| London
  Module1Certification["Módulo 1 — health operativo y pruebas aisladas 2026-12-09"]
  Module1Certification -->|usa checkout aislado y pruebas launcher/rollback/IPC/worker efímero| Evidence
  Module1Certification -->|estado PARTIAL; launcher productivo revalidado; ciclo semanal real pendiente| Log
  Module1OperationalRecovery["Eva worker restart/recovery verified 2026-12-10"]
  Module1OperationalRecovery -->|health, revision, observe-only, zero positions/orders checked| Evidence
  Module1OperationalRecovery -->|rollback verified; genuine weekly cycle remains pending| Log
  Module1OperationalRollback["Eva release rollback verified 2026-12-10"]
  Module1OperationalRollback -->|candidate health failed; known-good revision restored and reverified| Evidence
  Module1OperationalRollback -->|launcher reuse/maximization/no-console verified; weekly cycle pending| Log
  Module1LauncherOpen["Eva production launcher opened once through Explorer 2026-12-10"]
  Module1LauncherOpen -->|same window reused and maximized; health guards and no-console process/window checks passed| Evidence
  Module1LauncherOpen -->|that earlier prompt came from auth added 2026-12-07; no prompt remains in the active UI| Log
   Module1LauncherRepeat[`Eva launcher reopened from Explorer 2026-12-09 20:47 -05`]
   Module1LauncherRepeat -->|same maximized window, no launcher console residue, health and safety gates unchanged| Evidence
   Module1WeekendWake["ICT3_Weekend_Reconcile WakeToRun enabled 2026-12-09 20:52 -05"]
   Module1WeekendWake -->|task backed up, WakeToRun=true; AC wake timers important, DC disabled; power policy unchanged| Evidence
   Module1ManualNoOp["Controlled weekday task invocation 2026-12-09 21:05 -05"]
   Module1ManualNoOp -->|NoWeeklyAction, task result 0, service instance unchanged| Evidence
   Module1SessionReady["Interactive session and AC wake policy checked 2026-12-09 21:12 -05"]
   Module1SessionReady -->|v_jac active, WakeToRun true, AC important timers permitted; wake timer list requires elevation| Evidence
   Module1SessionReady -->|scheduled Friday-Monday execution remains unverified| Log
   Module1ManualNoOp -->|manual/no-op test is not scheduled weekly evidence| Log
   Module1WeekendWake -->|genuine Friday-Monday execution remains pending| Log
   Module1WeekendWake -->|verify scheduled task time plus supervisor-entry, lifecycle logs and health; TaskScheduler Operational disabled| Evidence
   Module1LauncherRepeat -->|weekly cycle pending; WakeToRun adjusted later, power policy unchanged| Log
  Module1FrontendAuth["Local API access without token restored 2026-12-10"]
  Module1FrontendAuth -->|commit 108ce21 introduced the token gate; removed from smc.py and app.js| Evidence
  Module1FrontendAuth -->|server remains on 127.0.0.1 with Host validation and same-origin checks for POST| Evidence
  Module1FrontendAuth -->|active app.js has no token prompt; local /api/notes GET returned 200 without auth| Evidence
  Module1FrontendAuth -->|stale token file remains unused; automatic review rejected deleting the file| Log
  Module1ServerRestart["Eva controlled restart 2026-12-10 08:22 Ecuador"]
  Module1ServerRestart -->|lifecycle restart returned success and a six-file state backup| Evidence
  Module1ServerRestart -->|HEALTHY/LIVE, MT5 connected, catalog 33, observe-only and no-entry guards preserved| Evidence
  Module1ServerRestart -->|scheduled Friday-Monday cycle remains pending| Log
  Module1TasksAudit["Windows task inventory 2026-12-10: two Module 1 tasks Ready, ten related tasks Disabled"]
  Module1TasksAudit -->|active supervisor and weekly task actions distinct; no active duplicate found in filtered inventory| Evidence
  Module1TasksAudit -->|real Friday-Monday cycle still pending| Log
  Module1ScheduledTaskStart["ICT3_Server_Supervisor task started service under controlled test 2026-12-10"]
  Module1ScheduledTaskStart -->|task LastTaskResult 0; new worker healthy, revision matches, observe-only and zero orders verified| Evidence
  Module1ScheduledTaskStart -->|historical result 1 cause unknown; genuine weekly cycle remains pending| Log
  Module1ScheduleGate["WeeklyCycle CheckOnly: Friday and Monday decisions verified 2026-12-10"]
  Module1ScheduleGate -->|Friday listener ReconcileOnly; Friday closed WeekendOff; Monday Normal| Evidence
  Module1ScheduleGate -->|dry-run only; real scheduled weekly cycle remains pending| Log
   HexMCP["Hex 3.7.0 dictado local + MCP stdio 2026-12-10"]
   HexMCP -->|configurado en opencode.json de la raíz| Agents
   HexMCP -->|expone tools.hex.* de solo lectura| Evidence
   HexMCP -->|conexión verificada; sin reuniones aún| Log
```

## Nodos vigentes

| Nodo | Autoridad | Relaciones |
| --- | --- | --- |
| `ENGRAM-CLOUD` | Memoria compartida activa por OAuth. | Contexto entre sesiones y handoffs; no sustituye evidencia local. |
| `AI-GRAPH-SOURCE` | `docs/AI_MEMORY_GRAPH.md`. | Fuente de relaciones para Graphify y actualización por tarea. |
| `AI-LOG` | `docs/ict3/BITACORA_IA.md`. | Registra cierres, evidencia, bloqueos y siguientes pasos. |
| `ICT3-CANONICAL-DOCS` | `docs/specs/ict3_master/`. | Centraliza arquitectura, estado, datos, dependencias, detectores y especificación. |
| `M15-ONLY-PROFILE` | `ict.py`, `ict3_contract.py` y tests del flujo activo. | D1/H4/H1/M15; M15 observa ruptura, POI y retest. M5/M1 no se solicitan en el flujo M15 activo. |
| `OBSERVE-ONLY` | `ict3_contract.py` y payload ICT3. | `mode=OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`. No constituye autorización de trading. |
| `WEEKLY-DOC-REPORT` | Bitácora y reportes semanales. | Puede resumir implementación, verificación y operación por separado. Su calendario o ID debe comprobarse antes de llamarlo activo. |
| `ICT2-PINNED` | `motor_smc/fuentes/ict2`, HEAD `f453bf2a9d35997cec774048a7ead25237399ac9`. | Runtime externo presente y fijado en el árbol validado. |
| `VALIDATION-20261207` | `docs/ict3/BITACORA_IA.md`, validación integral del diff no comprometido. | `pytest -q`: 222/222; `unittest discover -v`: 186/186; compileall, `node --check app.js` y `git diff --check`: PASS. Sin fallos ni skips; una advertencia no fatal de Pandas4 en ICT2. |
| `PR-ICT3-CONSOLIDATION-2` | Pull request `vjack666/SMC3.0#2`. | Abierto contra `main`, `mergeable_state=clean`; no se ha fusionado. El primer HEAD `108ce21` no tenía workflow en `main`/HEAD y recibió cero checks. El corte siguiente añade `.github/workflows/ict3-validation.yml` para PR/push a `main` con ICT2 fijado y suites completas. |
| `HEX-MCP-LOCAL` | `opencode.json` en la raíz + `%APPDATA%\hex\versions\3.7.0\hex.exe mcp`. | Dictado voz→texto y reuniones locales de solo lectura expuestas como `tools.hex.*`; instalación y conexión verificadas, flujo de transcripción pendiente de una grabación. |

## Relaciones de arquitectura

- `diario.py` aporta lecturas MT5 cerradas.
- `ict.py` fija el perfil D1/H4/H1/M15, el corte causal y el payload.
- `ict3_link.py` conserva la identidad causal del POI y la máquina de estados.
- `ict3_contract.py` publica y valida los invariantes observe-only.
- `ict3_confirm.py` conserva compatibilidad histórica M5/M1, pero el productor
  M15 activo no la usa para confirmar.
- `ict3_oos.py` mantiene cobertura sintética y real pendiente; su implementación
  todavía conoce segundos M5/M1, por lo que no se debe afirmar que rechaza esos
  marcos sin una comprobación adicional.

## Frescura

Graphify `update .` se ejecutó el 2026-12-10 con código 0 desde el binario del
checkout actual: 1138 nodos, 2871 aristas y 68 comunidades. El CLI refresca el
grafo de código; no extrae semántica Markdown. `/graphify --update` no está
disponible en esta sesión, así que esa extracción no se declara regenerada. El
grafo fuente y la bitácora se actualizaron manualmente. La allowlist mantiene
fuera `data/`, `datasets/`, `logs/`, runtime y auditorías históricas. Los
conteos de otras ramas o chats no se tratan como estado actual.

## Snapshot de Londres

- Fuente: tools/london/run_daily.py, tools/london/export_london.py y
  tools/london/publish_london.py. El corte es 08:15 Europe/London; las tareas
  locales disparan a 02:20 BST o 03:20 GMT en America/Guayaquil.
- Perfil activo: MetaQuotes-Demo. El catálogo usa DE40, USTEC y US500 para los
  índices compatibles. El feed no ofrece UKOUSD ni USOUSD; la captura reporta
  esas ausencias explícitamente.
- Evidencia del 2026-12-08: 33 símbolos contabilizados, 31 exportados, 2 no
  disponibles; 190/190 hashes del manifest verificados; 37 invariantes PASS.
  Prueba local sin publicación. latest.json conserva 2026-12-02; la verificación
  remota de esa última publicación pasó con 203 archivos.
- La rama local main está alineada con la rama remota. El commit del intento
  incompleto se conserva solo en una rama local de respaldo y no se publicó.
- El Programador tenía una tarea compuesta `ICT3_Londres_0815` además del par
  canónico. El 2026-12-08 se deshabilitó la compuesta; permanecen habilitadas
  `ICT3_Londres_0815_BST` (02:20) y `_GMT` (03:20), que crea el instalador.
  No se crearon tareas. La tarea 08:30 y el monitor de publicaciones de las
  09:00 se conservaron porque son procesos separados.
- El log del disparo GMT del 2026-12-08 muestra `export FAIL`, 4 archivos y
  `no se publica`. Una ejecución local posterior produjo 190 archivos de
  manifiesto, validación 9/9 y 37 invariantes PASS, pero usó `--no-publish`.
  `latest.json` sigue en 2026-12-02; el envío automático tras el arreglo aún
  requiere observar el próximo disparo y su verificación remota.
- El canal Operational del Programador de tareas está deshabilitado; no hay
  eventos detallados para reconstruir el error de exportación inicial. La
  fuente del instalador y el runbook define el par BST/GMT como canónico.
- Verificación actual: servicio Schedule en ejecución; ambas tareas usan
  inicio interactivo y próxima ventana 2026-12-09 02:20/03:20 GYE. La conexión
  MT5 coincide con el diario MetaQuotes-Demo y modo DEMO. Una publicación nueva
  sigue sin observarse; el PC/sesión MT5 debe estar disponible a la hora.

## RBNZ y cruces NZD — 2026-12-09

- `RBNZ-OCR-20261209` → el comunicado oficial informa un alza de 25 pb a 3,00%;
  nuevas alzas son probables si la inflación evoluciona según la proyección,
  con tiempo y magnitud dependientes del panorama de inflación.
- `ICT3-LONDON-NZD-20261209-0815` → captura publicada con offset MT5 de 7200 s
  y corte real 08:15 UTC; pares presentes EURNZD, GBPNZD, NZDCAD, NZDCHF,
  NZDJPY y NZDUSD. Sus relaciones técnicas están documentadas en
  `reports/ict3_london/snapshots/2026-12-09/london_0815/instruments/*`.
- El sesgo direccional de cinco de seis pares era compatible con NZD más fuerte,
  pero los seis seguían `WAIT_CONTEXT`. NZDUSD era alcista en D1/H4/H1/M15 con
  `long_in_premium`; la ruptura de PDH del 9-dic terminó con POI invalidado.
  NZDCAD y GBPNZD también muestran POI invalidado; NZDCHF seguía en retesteo y
  NZDJPY no tenía POI causal.
- El snapshot expone estados/zonas y eventos MT5, no OHLC completos; el feed es
  `PARTIAL_FEED` para los marcos consultados. Coincidencia temporal con OCR o
  rueda de prensa no prueba causalidad ni permite estimar reacción completa.
- Relación: el resultado macro puede apoyar un sesgo NZD como contexto, mientras
  las rupturas de liquidez/POI de ICT3 determinan si la estructura queda validada;
  en este corte no hay entrada autorizada ni confirmación de persistencia.
- Graphify `update .` posterior a esta revisión terminó con código 0:
  902 nodos, 2.181 aristas y 63 comunidades. Se actualizó el grafo de código;
  la extracción semántica Markdown sigue requiriendo `/graphify --update`, no
  disponible en esta sesión, y no se declara regenerada.

## Archivo histórico y replay de Londres — 2026-12-09

- `datasets/ict3_history_2y_2024-12-09_2026-12-09/` → descarga de 132 series
  D1/H4/H1/M15: 31 símbolos de MetaQuotes-Demo y 2 sustitutos Dukascopy para
  UKOUSD/USOUSD. Se distribuyen en 3.284 CSV por año/mes/proveedor; 2.143.909
  filas, 194 MB y SHA-256 verificado sin discrepancias. MT5 conserva el reloj
  bruto del bróker; offset de referencia +7200 s del 09-dic no se extrapola a
  fechas anteriores. Los precios Dukascopy son bid y permanecen separados.
- Estado del archivo: `PARTIAL`. La descarga terminó, pero el MT5 tiene huecos
  de 48–55 días en los cuatro marcos de DE40, US30, US500 y USTEC, entre julio
  y septiembre de 2025. Se revisaron US30M, US500M y USTECH100M; tick/contrato
  y cierres distintos impiden sustituir con seguridad los símbolos canónicos.
  No se halló alias CFD de MT5 para Brent/WTI; WTI y USO disponibles son equity
  y ETF, no los CFD faltantes.
- Los seis cruces NZD presentes en MT5 tienen cobertura de dos años en los
  cuatro marcos, sin OHLC inválido ni timestamps duplicados; el salto M15 mayor
  es ~49 h, compatible con fin de semana. La causa de invalidaciones aún no se
  analizó.
- `reports/ict3_london/reconstructed/2026/12/07/london_0815/` → replay del
  lunes 07-dic desde histórico MT5 actual, validación PASS, 31 símbolos,
  desfase +7200 s tomado de la captura del 09-dic, no medido el 07-dic.
  El aviso `RECONSTRUCTION_NOTICE.json` marca que no es captura original;
  29 estados `WAIT_CONTEXT`, 2 `OBSERVABLE_SETUP`, ninguno con
  `entry_authorized=true`. `latest.json` no se cambió y no hubo publicación.
- El archivo de barras no repone capturas ICT3 originales de dos años. Para
  backfills de fechas lejanas se necesita el offset histórico del servidor y
  confirmar/salvar los intervalos sin datos de índices.


## Certificación del laboratorio Fase 0 — 2026-12-09

- `PHASE0-LAB-20261209` queda en `PARTIAL`: no hay entorno Codex Cloud accesible; las pruebas son de una copia Windows aislada del checkout `28d16fd`. El `main` remoto verificado es `5b2a882` (40 archivos Markdown por delante).
- `ICT2-PINNED` corresponde al repo Git independiente `f453bf2a9d35997cec774048a7ead25237399ac9`; la identidad está verificada, la operación en MT5 no.
- `OOS-M15-ONLY-GAP`: el ICT3 activo es D1/H4/H1/M15 y observe-only, pero `ict3_oos.py` aún admite M1/M5 en generación sintética, inventario y prefijos. El replay histórico puede solicitar CSV M5/M1 al llegar a `RETESTING_POI`.
- `MT5-DATA-CERT-PARTIAL`: 8/8 CSV del paquete publicado y 3.084/3.084 CSV del archivo local concuerdan con sus manifiestos; faltan normalización histórica a UTC y atribución independiente. El archivo local cubre 31/33 instrumentos y 124 series.
- `SESSION-PUBLISH-GATE-CONFLICT`: el `latest` de Londres del 2026-12-09 tiene PASS técnico con 31/33; PR #3 sigue abierto/no integrable y requiere cobertura completa. No equiparar instrumentos faltantes de MT5 con fuentes sustitutas.
- Orden de implementación tras cerrar la Fase 0: G1 ICT-01/02 (supervisor y catálogo dinámico) → G2 sesiones/publicación y NY → G3 OHLC/FVG/radar → G4 recurrencia/trazabilidad → G5 replay OOS. Evidencia y denominadores constan en la bitácora; no se enviaron órdenes ni se alteró producción.

- Handoff Engram: conv_eU2NUMKjD9VqCBBUncOaC. Graphify local: 906 nodos, 2.185 aristas, 61 comunidades; no se regenero la extraccion semantica Markdown.

- El archivo local añade 200 CSV Dukascopy (147.382 filas, 10.950.405 bytes), separados del feed MT5. Sumados a 3.084 CSV MT5 hay 3.284 CSV y 2.143.909 filas; la carpeta completa contiene 4.798 archivos/194.427.787 bytes. El total previo 194.420.536 no se pudo reproducir.

## Autoridad vigente — arquitectura y ejecución — 2026-12-09

Este bloque prevalece sobre estados históricos anteriores cuando describen decisiones o estado operativo distintos.

- **Plan maestro:** `docs/ict3/00_PLAN_TRABAJO_ICT3.md`. La Fase 0 ya se hizo; ejecutar módulos completos, sin reiniciar auditorías generales.
- **Universo/proveedores (decisión cerrada):** 33 instrumentos = 31 MetaTrader 5 + Brent/WTI desde Dukascopy. No volver a investigar símbolos equivalentes ni alternativas. La selección está cerrada; la integración operativa de Dukascopy en vivo todavía debe verificarse. El archivo local existente tiene 132 series, 3.284 CSV y 2.143.909 filas; no volver a descargarlo.
- **Temporalidades/safety:** solo D1/H4/H1/M15; sin M5/M1 en análisis, confirmación, seguimiento o replay. Solo lecturas desde la cuenta DEMO configurada y verificada. `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`, cero órdenes.
- **Módulo 1 (snapshot histórico 9-dic, supersedido por evidencia del 10-dic):** el puerto cerrado, el bloqueo ACL y la imposibilidad de consultar tareas describen un intento anterior; no representan el estado actual. Véase el handoff operativo más reciente abajo.
- **Módulo 2:** siguiente módulo elegible para trabajo offline/aislado. Recuperar certificación de sesiones, PR #3 y lectura NY; no activar recurrencias hasta validar cortes y tareas instaladas.
- **Datos:** histórico existente solo requiere certificación de offset, huecos, calendario, procedencia, hashes, velas cerradas y restauración; no recrear el archivo.
- **Grafo local:** `graphify update .` actualiza el grafo de código cuando la sesión permite escritura. El estado semántico Markdown debe distinguirse y nunca declararse refrescado sin evidencia.

## Módulo 1 — revalidación previa del ciclo — 2026-12-09

- La tarea global `ICT3_Weekend_Reconcile` sigue `Ready`, resultado previo 0, viernes 2026-12-11 15:00 `-05:00`; `ICT3_Server_Supervisor` es la otra tarea M1 habilitada. Diez tareas relacionadas están deshabilitadas; no se observa acción M1 duplicada habilitada.
- Ruta inspeccionada: viernes con listener → `reconcile-weekend`; lunes, entrada `weekly-cycle` → `start` según fecha Ecuador. Prueba aislada de `test_supervisor_entry.py`: 5 passed. No equivale a ejecución real semanal.
- Health 2026-12-10T01:13:57Z: HEALTHY/LIVE, MT5 CONNECTED, frontend listo, catálogo 33, OBSERVE_ONLY_NO_ORDER, entry_authorized=false, PID 9008 / instancia `97e663e0f28c4f8a96adce96c8e33cb3`. Módulo 1 continúa parcial hasta ver el disparo viernes-lunes real.
- Revalidación del launcher 2026-12-09 20:18–20:22 Ecuador: dos eventos `APP_OPENED`; una ventana Edge SMC 3.0 con handle constante `87295816`, estado maximizado (`Restaurar` visible), cero procesos launcher/terminal residuales. Health mantuvo PID/instancia y las guardas. M1 sigue PARTIAL por el disparo semanal real pendiente. Corrección 2026-12-10: se retiró el token del panel; GET `/api/notes` activo sin autenticación respondió 200.
- Tarea semanal vigente: `Interactive`, `StartWhenAvailable=true`, `IgnoreNew`, `WakeToRun=false`, límite 5 min. Debe estar encendida la máquina con sesión iniciada para observar el trigger exacto; logon/unlock/resume no certifican el disparo de viernes/lunes.
- `powercfg /query SCHEME_CURRENT SUB_SLEEP RTCWAKE`: plan Equilibrado, AC `Important`, DC `Disabled`; la política junto con `WakeToRun=false` no garantiza despertar Eva para los disparos. No se alteró el plan global.

## Handoff Módulo 1 — 2026-12-09

- Engram: `conv_BpOya_Z9lXY0Bo_6Ropxh` registra estado parcial, pruebas, bloqueo operativo y continuación por Módulo 2.
- `.venv/Scripts/graphify.exe update .` terminó con código 0: 1.122 nodos, 2.833 aristas y 56 comunidades. Es evidencia de actualización del grafo de código; el CLI no extrae semántica Markdown y eso no se declara actualizado.

## Módulo 1 - cambio de runtime y ACL - 2026-12-09

- Commit aislado `a0a5cdc`: supervisor, logs, estados, backups y releases pasan a `runtime/ict3-server-lifecycle`. Los registros anteriores bajo `data/server-lifecycle` se preservan; la clave/estado anteriores sirven solo como compatibilidad y no se copian ni se cambia su ACL.
- Prueba focal repetida en checkout y worktree: 50 PASS / 5 SKIP; compilación y `git diff --check` pasaron. El supervisor no pudo iniciar: Windows denegó el cambio ACL con `icacls`; la ACL heredada contiene dos SID no resueltos con `Modify`, y la sesión bloquea la escritura en una carpeta creada con DACL estricta. El puerto 8766 sigue cerrado.
- No relajar ACL, guardar claves en una ruta no verificada, ni declarar launcher/tareas/recovery operativos. Inventario del Programador inaccesible. Módulo 1 `PARTIAL/BLOCKED`; continuar el trabajo aislado de módulos 2 y 4.
- Graphify reindexado después de estos cambios: 1.132 nodos, 2.867 aristas, 66 comunidades; el resultado cubre el grafo de código, no extracción semántica Markdown.

- 2026-12-09 cierre parcial (Codex/OpenCode): revisión completa de contratos/MD canónicos (AGENTS, CONTRATO_MEMORIA_IA, specs ict3_master, docs/ict3, docs/research). No se publicó código de producto. Reporte saneado publicado en rama dedicada `report/gpt-blockers-20261209` (commit `1f8b6a0`, base `origin/main 5b2a882`, sin PR a `main`). Ruta NY canónica verificada: `reports/ict3_newyork/latest.json` (existe, 2026-12-01 VALIDATED/PASS); `reports/ict3_ny/latest.json` incorrecta. Evidencia local: pytest 283 pass/7 skip/1 warning; unittest 201 OK/2 skip; node --check/compileall OK. ACL runtime OK/probe OK; fallo ACL histórico no reproducido. `server_lifecycle` actual: SUPERVISOR_OFFLINE/STALE_RECORD puerto 8766 cerrado (registro stale 2026-12-09T17:23:03Z, OBSERVE_ONLY_NO_ORDER, entry_authorized=false). Cambio local no publicado: `test_market_notices.py` símbolos `DE40/US500`. Engram save id 1 (`ict3/cierre/20261209-contratos-reporte-gpt`). Graphify código actualizado (1132 nodos/2865 aristas/67 comunidades); semántica Markdown no regenerada. Estado PARTIAL/BLOCKED (M1-M6 pendientes de certificación/cierre).

- **Módulo 1 — corrección de preflight 2026-12-09 21:21 Ecuador:** nueva lectura confirma ICT3_Weekend_Reconcile Ready/WakeToRun=true (supera el valor falso registrado en un preflight histórico), próxima ejecución viernes 11-dic 15:00 -05. powercfg confirma suspensión por inactividad  /Nunca en AC y DC; solicitudes activas requieren elevación y no se consultaron. Health 02:21Z mantiene HEALTHY/LIVE/MT5 CONNECTED/catálogo 33/OBSERVE_ONLY_NO_ORDER/entry_authorized=false. El ciclo programado real viernes-lunes sigue pendiente; Módulo 1 PARCIAL.


## Módulo 2 — auditoría local NY 2026-12-10

- `M2-NY-ROOT-CAUSE-20261210` → `/api/health` de Eva está operativo, pero `reports/ict3_newyork/latest.json` sigue en 2026-12-01.
- `M2-NY-ROOT-CAUSE-20261210` → checkout local: runner `tools/london/run_daily.py` y wrappers solo para Londres; ninguna tarea NY habilitada. Las seis tareas Londres inspeccionadas están deshabilitadas.
- `M2-NY-ROOT-CAUSE-20261210` → PR #3 (`75c1d992`) agrega despacho/certificación genéricos, pero usa catálogo y exportador MT5; UKOUSD/USOUSD quedan sin resolución, sin integración Dukascopy.
- `M2-NY-ROOT-CAUSE-20261210` → bitácora `docs/ict3/BITACORA_IA.md`; conclusión `PARTIAL`, causa y siguiente paso registrados. No hubo push, Actions, órdenes ni cambios de tareas.
- Confirmación remota del 2026-12-10: el `main` leído por GitHub conserva el puntero NY al 2026-12-01 (blob `8604a44…`); PR #3 abierto/no fusionable.

## Backfill histórico aislado — 2026-12-10

- `HISTORICAL-REPLAY-20261210` → `recovery_ict3_historical/replay_historical.py`: adaptador aislado que reutiliza `ict.analyze_cached` @ f453bf2 con datos CSV locales y reloj histórico congelado; idempotente, con resume y rango/sesión configurables.
- `HISTORICAL-REPLAY-20261210` → `motor_smc/fuentes/ict2 @ f453bf2`: único motor analítico; sin sistema paralelo, sin M5/M1.
- `HISTORICAL-REPLAY-20261210` → `datasets/ict3_history_2y_2024-12-09_2026-12-09`: MT5 31 + Dukascopy UKOUSD/USOUSD; offset broker +7200 s; warm-up 551 velas/TF.
- `HISTORICAL-REPLAY-20261210` → `session_schedule.py @77e7cf8`: london_0815, london_0830, newyork_0815; Asia = ventana reconstruida 00:00–08:00Z.
- `HISTORICAL-REPLAY-20261210` → `recovery_ict3_historical/CERTIFICACION.json`: 21 HISTORICAL_REPLAY PASS (replay 9-dic reproduce snapshot_id original `ba6b12adc7`), 3 UNRECOVERABLE (10-dic sin velas en archivo autorizado), 0 FAIL.
- `HISTORICAL-REPLAY-20261210` → `docs/ict3/BITACORA_IA.md`: cierre 2026-12-10 10:43 Ecuador, estado PARTIAL, causa raíz y siguiente paso (autorizar adquisición de velas del 10 dic).
- `HISTORICAL-REPLAY-20261210` ⟂ producción: sin push/merge, sin latest.json, sin tareas, sin órdenes, health HEALTHY/OBSERVE_ONLY_NO_ORDER intacto.


## Certificación histórica B4 — 2026-12-10
- `B4-HISTORICAL-CERTIFICATION` → `docs/ict3/B4_HISTORICAL_CERTIFICATION_PROCEDURE.md`: estados por proveedor/símbolo/marco/intervalo, calendario y offset histórico, cuarentena de replay, SHA-256 y restauración offline.
- `B4-HISTORICAL-CERTIFICATION` → archivo local `datasets/ict3_history_2y_2024-12-09_2026-12-09/`: verificador local `4e88fb4` `integrity=PASS`, 3.284/3.284 archivos, 2.143.909 filas; cobertura PARTIAL, 18.317 gaps brutos > paso, 16 >7 días; dos velas Dukascopy H4 abiertas hacen replay UTC INELIGIBLE. Calendario y offset MT5 histórico sin verificar; no mezclar ni rellenar.
- `B4-HISTORICAL-CERTIFICATION` → `docs/ict3/BITACORA_IA.md`: estado PARTIAL; implementación y pruebas específicas pendientes; Engram limitado por HTTP 429.

## 2026-12-11 — Nueva versión histórica y trazabilidad de fuentes
- `ICT3-HISTORY-2026-12-11` → `datasets/ict3_history_catalog.json`: la versión activa para trabajo B4 es `ict3_history_2y_2024-12-11_2026-12-11`; el paquete anterior se conserva en `legacy_unverified/` sin borrarlo.
- `ICT3-HISTORY-2026-12-11` → `docs/ict3/HISTORIAL_DATOS_Y_CAMBIO_PROVEEDOR.md` y `tools/london/history_sources.json`: MetaQuotes-Demo para 31 símbolos y Dukascopy exclusivamente Brent/WTI; rango UTC de dos años, D1/H4/H1/M15, versiones, hashes y no sustitución silenciosa.
- `ICT3-HISTORY-2026-12-11` → `reports/ict3_history_2y_2024-12-11_2026-12-11/verify_ict3_history.json`: integridad PASS (3.284 archivos, 2.141.039 filas, 160.005.276 bytes); cobertura PARTIAL, 18.319 intervalos sobre paso nominal, 16 huecos >7 días. Calendario histórico no versionado; replay UTC UNVERIFIED; no habilitar replay estratégico.
- `ICT3-HISTORY-2026-12-11` → `docs/ict3/BITACORA_IA.md`: adquisición nueva y catálogo registrados; archivo anterior preservado. No se modificaron tareas/servidor ni se colocaron órdenes.

## M2 — resultado de ventanas 2026-12-11
- `M2-FRIDAY-ICT2-PREFLIGHT-20261211` → `docs/ict3/BITACORA_IA.md`: Londres y NY: capturas con exit 2 por falta del checkout ICT2 fijado; lecturas `CANONICAL_BLOCKED`, `advance_gpt=false`. No hay crédito de captura ni snapshot nuevo.
- `M2-FRIDAY-ICT2-PREFLIGHT-20261211` → GitHub `reports/ict3_london/latest.json`: 2026-12-09 VALIDATED/190; `reports/ict3_newyork/latest.json`: 2026-12-01 VALIDATED/202; punteros sin cambio al cierre de la ventana.
- `M2-FRIDAY-ICT2-PREFLIGHT-20261211` → runtime canónico `6dd8c7f`: `motor_smc/fuentes/ict2` ausente. Candidato aislado en `C:\Users\v_jac\.codex\worktrees\ict3-m2-preflight-20261211\SMC3.0` cargó cinco componentes del motor con pin Git real y cero llamadas a MT5; no hubo captura/publicación/órdenes. Runtime, tareas, cuenta y reloj intactos.
- `M2-FRIDAY-ICT2-PREFLIGHT-20261211` → riesgo separado de lunes: absent/zero-byte Brent Sunday M15 puede abortar antes de lunes; diagnóstico de feed fechado pendiente. Mantener horarios Brent lunes 01:00 UTC y WTI domingo 23:00 UTC; no relajar vela final ni cambiar proveedor.

## Investigación de huecos de índices — 2026-12-11
- ICT3-MT5-GAP-PROBE-20261211 → eports/ict3_gap_recovery_2026-12-11/mt5_same_server_probe.json: MetaQuotes-Demo DEMO build 6389, 16 consultas D1/H4/H1/M15 para DE40/US30/US500/USTEC, cero barras nuevas.
- ICT3-INDEX-REFERENCE-20261211 → datasets/reference_dukascopy_indices_2025-07-15_2025-09-10/manifest.json: 16 archivos Dukascopy, 25.396 filas, referencia con hashes; no sustitución MT5 ni replay estratégico.
- ICT3-INDEX-REFERENCE-20261211 → datasets/ict3_history_catalog.json: REFERENCE_ONLY_NOT_MT5_GAP_FILL; versión MT5 activa sin cambios, B4 PARTIAL.

## 2026-12-11 — Page de estado y backlog ICT 3.0
- `ICT3-PLAN-PAGE-20261211` → Page `page_a7e4677c52048191ac2160b90887874b`: corte 09:15 Ecuador, backlog P0/P1/P2 y cinco acciones; evidencia contrastada con `vjack666/SMC3.0@6dd8c7f` y Pages fuente.
- `ICT3-PLAN-PAGE-20261211` → bitácora `docs/ict3/BITACORA_IA.md`: captura Londres/NY del 11-dic fallida por pin ICT2 ausente en runtime; candidato aislado no equivale a despliegue ni publicación.
- `ICT3-PLAN-PAGE-20261211` → estado recurrente M2 `PARTIAL / NO CERTIFICADO`; conservar observe-only y no contar el 11-dic como sesión válida.

## M1 Eva — incidente 2026-12-11
- `docs/ict3/00_PLAN_TRABAJO_ICT3.md` / `docs/ict3/BITACORA_IA.md` → Eva: 09:11 Ecuador, puerto 8766 cerrado, supervisor CIRCUIT_OPEN, worker ausente, revisión fuente esperada coincidente; último health MT5 UNAVAILABLE/MT5ConnectionError; guardas OBSERVE_ONLY_NO_ORDER y entry_authorized=false.
- Log de MetaTrader correlaciona desconexiones MetaQuotes-Demo (03:56:59, 04:06:20, 08:45:43) y autorización DEMO 08:46:09; cuenta/servidor configurados coinciden por comprobación booleana, terminal único en sesión activa 1. Causa raíz de las pérdidas no determinada; no exponer credenciales.
- `ICT3_Weekend_Reconcile`: habilitada/Ready, próxima viernes 15:00 Ecuador. No hubo cambios ni recuperación: START/OPEN-APP sin worker pueden eludir el circuito abierto. M1 PARTIAL hasta resolución segura y bordes reales viernes/lunes; no confundir WEEKEND_OFF cuando ya estaba caído con cierre. Sin órdenes y separado de M2.

## M1 Eva — corrección aislada de circuito, 2026-12-11
- `SMC3.0.worktrees/module1-server-20261209/server_lifecycle.py` → guarda de estado: mientras `CIRCUIT_OPEN`, rechaza START/OPEN-APP/RESTART/RELOAD; no rearma ni inicia worker. No desplegado en Eva.
- `test_circuit_open_gate.py` + `test_server_lifecycle.py` + `test_supervisor_entry.py` → 44 PASS, 2 SKIP; diff check con CRLF configurado PASS; Graphify worktree 1.115 nodos / 2.877 aristas / 57 comunidades.
- `docs/ict3/BITACORA_IA.md` → parche y prueba aislados separados de estado real; M1 sigue PARTIAL hasta ciclo semanal real y ruta segura para revisión del circuito. Sin cambios a runtime, tareas o M2.

## 2026-12-11 — Decisión de adaptación ICT3 a cambios de entorno
- `ICT3-ADAPTIVE-PROFILE` → `docs/ict3/00_PLAN_TRABAJO_ICT3.md` Módulo 7: adaptación pendiente ante cambio de computadora/terminal/cuenta DEMO/broker/proveedor; fingerprint y perfil versionados, validación de reloj/mapeos/cobertura y continuidad de datos compatibles.
- `ICT3-ADAPTIVE-PROFILE` → segmentación por procedencia: no mezclar históricos incompatibles; continuar con símbolos aceptados y marcar parcial los demás; fuentes nuevas son candidatas hasta verificar compatibilidad.
- `ICT3-ADAPTIVE-PROFILE` → seguridad: mantener DEMO, `OBSERVE_ONLY_NO_ORDER`, credenciales fuera de logs; cuenta REAL sigue rechazada.
- Estado: requisito aprobado, diseño/código/pruebas pendientes; `diario.verify_account()` aún falla ante login/servidor distintos.

## 2026-12-11 — Adquisición automática ante faltantes
- `ICT3-ADAPTIVE-PROFILE` → decisión del usuario: descargar datos faltantes sin pedir permiso por cada ejecución, desde el proveedor aprobado para el símbolo y dentro de la política configurada.
- Descarga → ruta/segmento versionado, recibo y SHA-256; validación de formato, cobertura, reloj, gaps, duplicados y vela cerrada antes del análisis/publicación; reanudación idempotente.
- Si la fuente asignada no tiene el tramo: `PARTIAL/UNAVAILABLE`, mantener visible el faltante y continuar con las series válidas; sin fallback no aprobado, mezcla, sobrescritura ni datos fabricados.
- Estado del módulo: requisito aprobado; diseño/código/validación de adquisición pendientes. No se descargaron datos en esta actualización documental.

## M2 — pin ICT2 en runtime y contador 0/10 (2026-12-11)
- M2-ICT2-PROVISION-20261211 → runtime ict3-session-runtime/SMC3.0: checkout sparse real de upstream ICT2 en motor_smc/fuentes/ict2, origin aprobado, detached f453bf2a9d35997cec774048a7ead25237399ac9, .git/HEAD real y limpio.
- M2-ICT2-PROVISION-20261211 → preflight en entorno de tareas: Python .venv y cwd runtime canónicos; ict.engine() cargó cinco componentes, guard MT5 initialize = cero; sin captura/publicación/órdenes. Commit runtime 6dd8c7f sin cambio, estado conserva el cache Dukascopy previo.
- M2-ICT2-PROVISION-20261211 → aceptación: 0/10. Londres y NY del viernes 11 fallaron y quedan excluidos. Primeras sesiones elegibles lunes 14 dic, horas Ecuador London 02:20/02:40 y NY 07:16/07:30. Requerir captura programada, cobertura total aprobada, manifest/hash exacto remoto y reader programado PASS; objetivo diez sesiones del 14 al 18 dic si todas pasan.
- M2-ICT2-PROVISION-20261211 → rollback escrito en candidato preflight; mover solo la dependencia exacta de regreso al staging si origin, HEAD, .git/HEAD, árbol limpio y destino se verifican; no ejecutado.
- M2-ICT2-PROVISION-20261211 → salud local 8766: sin listener / health rechazado; dos procesos supervisor observados sin salud atribuida. Release lead avisado; no hubo cambio de tareas ni supervisor. Lunes antes de 02:20 Ecuador queda libre de jobs M2 para evaluación M3–6, sujeto al health gate de ese objetivo.
- M2-ICT2-PROVISION-20261211 → staging incompleto local-source en `.codex/worktrees/ict3-m2-pin-stage-20261211/ict2`: queda aislado, no referenciado por runtime; la herramienta rechazó eliminación recursiva por política y se dejó intacto.

## Contrato de timestamps UTC para M6 — revisión read-only 2026-12-11
- M6-UTC-CERT-GATE-20261211 → candidato codex/ict3-06-07-20261211: session_certification requiere offset compensado, reloj tick max_last_tick_time y engine_cutoff=cutoff+offset; run_daily LIVE sigue compensate/etiqueta legacy, collect_opening resta offset, exportador conserva engine_cutoff global compensado frente a capturas por símbolo raw UTC.
- M6-UTC-CERT-GATE-20261211 → contrato comunicado: evidencia explícita UTC_VERIFIED/UTC y API/source revision; raw epochs/cutoff UTC para freshness, opening y export; reloj de captura como gate aparte. Mantener frescura de velas cerradas D1/H4/H1/M15, cobertura total, identidades/rutas, hashes, LIVE/observe-only y no promoción parcial/recovery.
- M6-UTC-CERT-GATE-20261211 → pruebas recomendadas y fuente oficial en docs/ict3/BITACORA_IA.md. Sin cambios al worktree M3–6, runtime, tareas o ejecuciones.

## Revisión final UTC M6 — candidato 2026-12-11
- M6-UTC-CERT-GATE-20261211 → codex/ict3-06-07-20261211: verificación read-only confirma raw UTC para LIVE/freshness/apertura/export, provenance UTC_VERIFIED y API/source revision, cutoff sin compensación y check separado de corroboración de reloj de captura.
- M6-UTC-CERT-GATE-20261211 → reporte de candidato refiere 345 pruebas aprobadas; no acredita live ni altera M2 0/10. Sin cambios/pruebas/capturas por esta revisión.

- M2 checkpoint 2026-12-11 17:15 UTC -> pin ICT2 f453bf2a9d35997cec774048a7ead25237399ac9 pasó preflight en el intérprete/cwd exactos de las tareas con MT5.initialize bloqueado; 5 componentes. Viernes London/NY capture+read fallidos, exclusión 0/10; remote latest London 2026-12-09, NY 2026-12-01. Próxima pareja lunes 14-dic Ecuador; seguimiento laboral 07:50, id 90cc046c-7c91-433a-9f94-bf45b6a67509.

- M2 feed-risk 2026-12-11 -> canonical runtime 6dd8c7f solicita domingo Brent y puede abortar antes del lunes; Dukascopy schedule muestra Brent Mon-Fri y WTI Sunday reopen. Candidate c029d42 aislado: calendar skip Brent Sunday, exige M15 reopen WTI Sunday/Brent Monday, mantiene final candle; 45 pruebas offline; no promoción. Live 0/10, runtime/tasks unchanged, awaiting M3–6 deployment coordination and Dec14 actual feed.

- M2 deployment 2026-12-11T17:46Z -> runtime 6dd8c7f received only tested dukascopy_session.py from candidate c029d42; original SHA d0215801...b313b1 backed up and verified, new SHA d9f91fac...f853f. Scheduler-engine no-MT5 preflight passed; 45 offline tests; tasks unchanged; M2 live count 0/10 awaiting Dec14 dated feed + final M15 proof. Follow-up automation now includes oil open/final candle checks.

- Runtime dispatcher preflight 2026-12-11 -> exact scheduled Python/cwd resolved session_dispatch.py -> run_daily.py -> dukascopy_session.py to runtime source, un_daily.duka exact same deployed module; MT5 initialize guarded, no capture. M2 heartbeat 90cc046c-7c91-433a-9f94-bf45b6a67509 now checks dated raw oil hashes, WTI Sunday/Brent Monday M15 open, and exact final finalized candle.

- M2 weekend gate -> pre-existing ICT3_Weekend_Reconcile unchanged; mode WeeklyCycle, next Fri 15:00; startup gate returns WeekendOff without port 8766 listener. Listener absent at check; no override/run/task edit.


## M2 — corrección de archive-root para sesiones 0815 (2026-12-11)
- M2-ARCHIVE-ROOT-20261211 → tareas Windows habilitadas ICT3_Session_{london,newyork}_0815_{capture,read}: acción conservada; solo cambia argumento de archivo desde ruta inexistente a la ruta existente verificada.
- M2-ARCHIVE-ROOT-20261211 → se validó el archivo datasets/ict3_history_2y_2024-12-11_2026-12-11, manifest SHA-256 69c8019b8c3474f9546cea97ef7273487067ed53862cda344ac818e232f4b0dc; el lector del runtime verificó ocho series de petróleo y 25 chunks por serie. Esto valida archivo local, no feed ni captura live.
- M2-ARCHIVE-ROOT-20261211 → respaldo XML y rollback.ps1 por tarea en .codex/worktrees/ict3-m2-duka-sunday-20261211/rollback/task-archive-root-20261211-1305-0500; contador sigue 0/10; siguen únicamente las ejecuciones programadas Monday 14-dic.


## M2 — monitor no visible en el contexto actual (2026-12-11)
- M2-MONITOR-CONTEXT-20261211 → automation ID previo no accesible en el contexto actual y no figura en las 12 tareas enumeradas; estado global desconocido, no declararlo activo ni eliminado.
- M2-MONITOR-CONTEXT-20261211 → continuar verificaciones desde el objetivo activo; no crear duplicado; los 4 jobs Windows siguen siendo la autoridad para sus próximas horas/resultados.


## M2 — suite offline del pipeline (2026-12-11)
- M2-PIPELINE-OFFLINE-20261211 → runtime HEAD 6dd8c7f, cinco suites dirigidas con el Python de las tareas: 51 passed; incluyen stale/partial/recovery gate, hashes, idempotencia, retry y publicación fallida recuperable.
- M2-PIPELINE-OFFLINE-20261211 → evidencia de software únicamente; no concede crédito live M2 ni sustituye captura, manifest/hash remoto y reader programado.


## M2 — parser de tareas preflight (2026-12-11)
- M2-TASK-PARSER-20261211 → cuatro acciones Windows existentes pasaron por session_dispatch.main con el Python/cwd de producción y dispatch stubbed: sesión/fase correctas y archive-root propagado; no se llamó captura, lectura, MT5, red ni cuenta.
- M2-TASK-PARSER-20261211 → preflight técnico no es evidencia live, no modifica 0/10.


## M2 — precondición de publicación remota (2026-12-11)
- M2-PUBLISH-HEAD-20261211 → lectura git ls-remote: main remoto y HEAD del runtime de tareas coinciden en 6dd8c7f578047171454886a149c88bf89b539202.
- M2-PUBLISH-HEAD-20261211 → push_paths exige igualdad de HEAD y restringe la lista de paths; escritura/auth push real sin verificar hasta una ejecución programada, sin push de prueba ni GitHub Actions.


- M2-PUBLISH-HEAD-20261211 → author/committer identities y credential.helper=manager configurados; token/secret no leído. La escritura GitHub sigue sin probar hasta el push normal de la tarea.


## M2 — matriz de aceptación 9 requisitos (2026-12-11)
- M2-ACCEPTANCE-MATRIX-20261211 → PR #3 fusionado/CI, routing Dukascopy dual implementado, suites offline 51 PASS, fallo cerrado de latest antiguo, idempotencia y recovery offline; estos prueban software/integración.
- M2-ACCEPTANCE-MATRIX-20261211 → cobertura live 33/33+132/132, publicación/lectura remotas nuevas, recuperación real de proveedor y recurrencia 10/10 siguen pendientes; London latest 09-dic 31/33, NY latest 01-dic; conteo 0/10.
- M2-ACCEPTANCE-MATRIX-20261211 → aceptación final exige diez sesiones programadas completas durante cinco días hábiles; diagnósticos/tests/replays no cuentan.


## M2 — rutas de configuración listas (2026-12-11)
- M2-CONFIG-PATH-PREFLIGHT-20261211 → las cuatro tareas 0815 pueden abrir su account-config y el archive-root existe; verificación de path/readability sin leer contenido ni exportar credenciales.
- M2-CONFIG-PATH-PREFLIGHT-20261211 → no es prueba de login/terminal ni captura; ejecución live pendiente.

### Revalidación del runtime M2 después del pin (2026-12-11)

```mermaid
flowchart LR
  TaskCapture["Tareas programadas Londres/NY capture"] -->|dispatcher en runtime limpio| Runtime["Runtime 6dd8c7f"]
  Runtime -->|ICT2 real detached| Pin["ICT2 f453bf2a"]
  SchedulerPython["Python/CWD de Scheduler"] -->|load_engine real: 33 símbolos; MT5 initialize bloqueado| Runtime
  Archive["Archivo de dos años; manifest hash verificado"] --> TaskCapture
  RemoteLatest["Main: Londres 9-dic; NY 1-dic"] -->|sin evidencia fresca; 0/10| Objective["M2 10 sesiones scheduled, remote proof y read"]
```

- El pin ya carga en preflight, pero las capturas/lecturas programadas del viernes fallaron y no cuentan. Próxima ventana: lunes 14-dic; gates de frescura, cobertura, hashes, publicación remota y lectura permanecen pendientes de prueba real.
### Divergencia UTC del runtime M2 y ensamblaje coordinado (2026-12-11)

- La referencia oficial de MetaQuotes define `copy_rates_from_pos` con tiempos de barras UTC. El runtime M2 `6dd8c7f` aún usa `interpretation="compensate"`; el candidato M3–M6 usa UTC raw, offset cero y check `capture_clock_utc`. Aún sin despliegue ni evidencia live.
- `M2` transfiere a M3–M6 el commit candidato `c029d42b4e85ffeb22d07d58a962d8a627d57f94` para horarios reales WTI/Brent (12 tests específicos pass; archivo SHA-256 `d9f91facc58797d5db688695f0ccd2d8b7382c03b5f7c6dfc37acdd1f2cf853f`). M3–M6 ensamblará un único candidato UTC+Dukas y repetirá regresión completa; sin runtime/task writes antes de coordinación y ventana segura.
- La meta de diez sesiones sigue 0/10; la próxima ventana programada es lunes 2026-12-14.
### Candidata combinada M2–M3/M6 y gate de health (2026-12-11)

- El candidato coordinado tiene la misma versión `dukascopy_session.py` que el runtime (SHA-256 `d9f91facc58797d5db688695f0ccd2d8b7382c03b5f7c6dfc37acdd1f2cf853f`, blob `bda5ea78479dedfef8bd4ee3a2f120e8b6ac49c0`) y raw UTC. El lead reportó regresión combinada 349 pass, 1 warning; no es evidencia LIVE.
- 8766 no tenía listener y `/api/health` falló al comprobar; no se arrancó ni desplegó. El gate de promoción coordinada sigue pendiente de health/revisión/worker/feed y ventana segura. Cuatro tareas M2 Ready/Enabled para el lunes, sin corridas activas; latest remoto aún 9-dic Londres y 1-dic NY; objetivo 0/10.
### Diagnóstico de health 8766 (2026-12-11 13:50 Ecuador)

- Solo lectura de `status.json`/`supervisor.log`: `CIRCUIT_OPEN`, supervisor PID presente, worker nulo, sin listener. Se agotaron tres recuperaciones después de `worker_health_failed`. La última respuesta registró `DEGRADED`, engine LIVE, catálogo 33, pero `mt5_connected=false`/`MT5ConnectionError`. Se informó al lead; no se inició el servicio ni se desplegó. Health/feed gate sigue pendiente; M2 0/10.
### Revisión de UTC de fallo y conectividad MT5 (2026-12-11 13:53 Ecuador)

- `worker_health_failed` está fechado `2026-12-11T08:57:15Z` = 03:57:15 Ecuador; se corrige la conversión local equivocada del registro anterior.
- Lectura puntual con Python/CWD de Scheduler: terminal existente conectada, Demo verificado, ticks 31/31 en rutas MT5 tras resolver aliases explícitos. Sin login/balance, OHLC, cambio de cuenta ni órdenes. No es frescura/cierre M15 ni live session.
- Health 8766 sigue abajo (`CIRCUIT_OPEN`, worker null). No restart/deploy; M2 0/10 hasta ventanas programadas con cobertura y prueba remota.
M2Status20261211["M2 2026-12-11 14:05 Ecuador: PARTIAL, Friday scheduled capture/read 4/4 exit 2, recurrence 0/10; archive-root path and manifest SHA verified read-only; supervisor CIRCUIT_OPEN, worker null; next sessions Monday 2026-12-14."]
M2Status20261211 -->|logged in| Log["docs/ict3/BITACORA_IA.md"]
M2Status20261211 -->|does not certify| Evidence["scheduled capture, exact remote hash, and scheduled read pending"]
M2Status20261211 -->|deployment held by| Module1Health["CIRCUIT_OPEN / worker null"]

M2Coordination20261211["2026-12-11 14:08 Ecuador: M3–M6 lead confirms CIRCUIT_OPEN, worker null, no 8766 listener; no safe deploy window before Monday without health PASS."]
M2Coordination20261211 -->|confirms gate for| M2Status20261211["M2 status 0/10 pending scheduled evidence"]
M2Coordination20261211 -->|reported in| Log["docs/ict3/BITACORA_IA.md"]

M2ICT2Preflight20261211["2026-12-11 14:10 Ecuador: exact Scheduler Python/CWD passed export_london.load_engine and ict.engine with real ICT2 Git pin f453bf2a; five modules, D1/H4/H1/M15; no MT5 or capture."]
M2ICT2Preflight20261211 -->|reduces prior pin failure risk for| M2Status20261211["M2 status remains 0/10 pending live sessions"]
M2ICT2Preflight20261211 -->|logged in| Log["docs/ict3/BITACORA_IA.md"]

M2WaitingAudit20261211["2026-12-11 14:14 Ecuador: no new runs, 0/10; four tasks ready Monday, GitHub latest London 2026-12-09 and NY 2026-12-01; supervisor CIRCUIT_OPEN, worker null."]
M2WaitingAudit20261211 -->|awaits genuine scheduled evidence| Evidence["remote manifest/hash and successful scheduled read"]
M2WaitingAudit20261211 -->|recorded in| Log["docs/ict3/BITACORA_IA.md"]

## M1 — Recuperación acotada en espera del límite semanal (2026-12-11)

- El checkout principal contiene recuperación única fail-closed y recuperación del estado persistente; suite local 51 PASS / 2 SKIP. Backup conocido con hash en bitácora; sin commit/publicación.
- A 14:53 Ecuador: `CIRCUIT_OPEN`, worker null, PID supervisor 3220 todavía presente con código cargado antiguo, puerto 8766 cerrado, MT5 reportado `UNAVAILABLE`; tarea Friday 15:00 habilitada. Por ventana breve no se fuerza reinicio/recuperación antes del corte.
- El viernes no certifica drenaje porque el worker ya faltaba. M1 `PARTIAL`; falta observar el trigger real del lunes 14-dic, recuperación/health nueva y posterior viernes con worker que realmente se detenga. No órdenes; no alterar calendario ni M2.

- **M1 límite viernes observado (2026-12-11 15:00 Ecuador):** tarea `ICT3_Weekend_Reconcile` result 0 y próxima ejecución lunes 00:00; status `STOPPED`, razón `WEEKEND_SCHEDULED_SHUTDOWN`, sin listener. Antes del borde ya faltaba worker, así que el registro `worker_stopped` no prueba drenaje real. Circuito persistente sigue OPEN/no attempt; M1 PARTIAL hasta el arranque real lunes y un viernes posterior con worker activo.

## Bitácora semanal ICT3 — 2026-12-11

- `WEEKLY-DOC-REPORT` → `docs/ict3/bitacoras_semanales/ICT3_bitacora_2026-12-11.md`; resume commits, pruebas y evidencias del checkout, y mantiene separados `IMPLEMENTADO`, `VALIDADO` y `OPERATIVO`.
- Fuentes de trabajo: `docs/ict3/00_PLAN_TRABAJO_ICT3.md` y `docs/ict3/BITACORA_IA.md`; `COLA_TECNICA_CONTINUA.md` no está presente en el checkout de este corte.
- Estado al corte: snapshot Londres 2026-12-09 validado; M1 y M2 parciales; ejecución semanal de viernes completada sin worker activo que drenar; próxima comprobación M1 lunes 2026-12-14 00:00 Ecuador.
- Se preservan los registros técnicos, pruebas, snapshots y resultados originales.

## 2026-12-11 - AI structure summary closure
- Recorded at: 2026-12-11T17:48:03.965-05:00
- Scope: folder inventory and file responsibility mapping using graphify-out/graph.json only.
- Constraint: no Markdown file was opened or read during analysis.
- Result: the graph includes SMC3.0, mensajeria IA, the root bridge and additional audit, scratch and worktree copies; graph membership alone does not establish runtime status.
- Persistence: closure saved to shared Engram.

## 2026-12-11 - Graph island verification closure
- Recorded at: 2026-12-11T18:03:26.175-05:00
- Verified 556 active nodes; no active node has degree zero.
- The smc.py component reaches 333 active nodes across 16 backend files.
- Frontend, root bridge and messaging appear in separate graph components; runtime connections require separate verification.
- Later inspection of test_ict3_http_integration.py shows that the active M15 path does not request M5/M1 after a retest; ict3_confirm.py is a historical compatibility adapter.
- Visual islands may represent symbol communities, external libraries, tests or archived copies and do not by themselves establish runtime disconnects.

## 2026-12-11 - M5/M1 removal instruction
- Recorded at: 2026-12-11T18:07:44.952-05:00
- Decision: keep the active ICT3 pipeline M15-only and remove historical M5/M1 reads rather than wiring the isolated adapter.
- Graph evidence: no active-backend connection to ict3_confirm.py was recorded; subsequent HTTP test inspection shows the M15-only path does not request M5/M1.
- Codex must verify no M5/M1 read remains on the normal /api/ict path and update obsolete historical tests/contracts accordingly.

## 2026-12-11 - Encaje del seguimiento automático de pares

- El plan maestro asigna el descubrimiento dinámico, radar y cuatro gráficos por instrumento al Módulo 3; la watchlist es salida y no filtro de descubrimiento.
- La propuesta de ordenar por cercanía y mostrar el estocástico como contexto es una ampliación propuesta para M3, no una funcionalidad certificada.
- La certificación de datos corresponde a M4, la evaluación fuera de muestra a M5 y la integración y release a M6. Conservar D1/H4/H1/M15 y observación sin órdenes.
- Evidencia: `docs/ict3/00_PLAN_TRABAJO_ICT3.md`, secciones Módulos 3–6; nueve pruebas del monitor pasaron previamente con datos simulados. No se verificó operación MT5 en vivo.

## 2026-12-11 - Plan de automatización del seguimiento

- `docs/ict3/PLAN_AUTOMATIZACION.md` propone un agente de seguimiento continuo con contexto persistente por instrumento, eventos causales y noticias entregadas por el sistema.
- El plan maestro enlaza la propuesta desde M3; M1 y M4–M7 proporcionan supervisión, calidad de datos, evaluación, integración y adaptación.
- Mantener observe-only, D1/H4/H1/M15 y el descanso semanal vigente hasta definir y verificar su convivencia con la supervisión continua. No hay agente desplegado ni operación 24 horas certificada.
