# Bitácora IA — SMC 3.0

Registrar cada cierre documental o técnico con estado, evidencia, límites y
siguiente paso. Fechas y horas en America/Guayaquil.

## 2026-12-07 18:14 — Cierre de revisión del supervisor ICT3

- **Objetivo:** cerrar los tres hallazgos de la revisión fresca del ciclo de
  vida: bypass directo de `abrir-smc.cmd`, ausencia de recuperación por salud
  de un worker vivo y cobertura incompleta del fingerprint/rollback.
- **Estado:** `IMPLEMENTED_AND_VERIFIED`; no se creó commit.
- **Cambios:** `abrir-smc.cmd` delega exclusivamente a
  `.venv\Scripts\pythonw.exe tools\ict3_open_app.py`, preservando ejecución sin
  consola, mutex, reutilización de ventana, foco y maximización. El supervisor
  sondea `/api/health` cada 5 segundos; después de 15 segundos persistentes en
  estado stalled/degraded/inaccesible ejecuta stop/restart controlado, cuenta
  esas recuperaciones en el circuito y abre el circuito tras tres fallos en
  10 minutos. El fingerprint y releases incluyen ahora frontend desplegable,
  launcher CMD, Python/Pythonw y PowerShell/CMD de `tools/`, con validación de
  rutas para restauración.
- **Evidencia:** regresiones focales 71 passed, 7 skipped; IPC/proceso Windows
  real 5 passed; parser PowerShell 5/5; `pytest -q` 273 passed, 7 skipped;
  `unittest discover -q` 201 passed, 2 skipped; compileall y `git diff --check`
  PASS. Persiste únicamente la advertencia Pandas4 no fatal del ICT2 fijado.
- **Límite:** no se registraron tareas ni se ejecutó MT5 real. Los skips
  corresponden a superficies GUI/IPC marcadas como interactivas.
- **Siguiente paso:** revisión final del diff; después, validación operativa
  interactiva con MT5 si se requiere.

## 2026-12-07 18:02 — Recuperación selectiva del supervisor ICT3

- **Objetivo:** recuperar desde `origin/ict3-ny-read-test-20261127` solo el
  ciclo de vida del servidor requerido por los lanzadores Windows, sin traer
  publicación London/NY ni rutas de órdenes.
- **Estado:** `IMPLEMENTED_AND_VERIFIED`; no se creó commit.
- **Cambios:** supervisor único autenticado por named pipe, listener exclusivo
  en `127.0.0.1:8766`, mutex y comprobación de identidad/propietario,
  reinicio con circuito de fallos, backup de estado, rollback de fuentes en
  reload, cierre controlado por stdin y reconciliación semanal Ecuador
  viernes 15:00/lunes 00:00. El servidor conserva el token Bearer propietario,
  añade `/api/health` solo lectura y `mode=OBSERVE_ONLY_NO_ORDER`. Se recuperaron
  las rutas Windows/desktop necesarias y se convirtió el lanzador legado
  `monitor_8766.pyw` en compatibilidad que delega al supervisor.
- **Compatibilidad:** `tools/__init__.py` evita que los nuevos módulos de
  herramientas oculten `tools.*` del ICT2 fijado. El shortcut usa el icono del
  `pythonw.exe` real porque el árbol no contiene `assets/ict3.ico`.
- **Matriz:** focused lifecycle/health/desktop/weekend/auth: 88 passed, 7
  skipped; Windows IPC/propiedad/recovery real: 5 passed; PowerShell parser:
  5 scripts PASS; `pytest -q`: 270 passed, 7 skipped; `unittest discover -q`:
  200 passed, 2 skipped; compileall PASS. Una advertencia Pandas4 no fatal del
  checkout ICT2 permanece.
- **Limitaciones:** no se registraron tareas de Windows ni se tocó una
  instancia MT5 real; los skips normales son GUI/interfaz interactiva.
- **Siguiente paso:** revisar el diff y registrar tareas Windows en una sesión
  interactiva cuando se quiera operar la instancia local.

## 2026-12-07 17:39 — Verificación remota del PR #2

- **Objetivo:** comprobar que el pull request creado para la consolidación
  existe y revisar la advertencia visible en la interfaz.
- **Estado:** `VALIDATED_REMOTE_PR`.
- **Evidencia remota:** PR
  `https://github.com/vjack666/SMC3.0/pull/2`, abierto contra `main`, con el
  commit `108ce216a4868df0655885fd39823264f33b9bba`, 21 archivos modificados,
  `mergeable_state=clean`, sin conflictos y sin merge realizado.
- **Diagnóstico de interfaz:** la página integrada de GitHub no tenía sesión
  iniciada y mostraba `Sign in`; la creación sí fue autenticada y confirmada
  por la API de GitHub. La pestaña `Checks` muestra 0 checks y no existen
  `check_runs` ni `statuses` registrados para el HEAD. Actions conserva un
  workflow histórico con estado `active`, pero `.github/workflows/` no existe
  en `main` ni existía en el primer HEAD del PR; ese workflow solo escuchaba
  `push` en `fix/ict3-m15-causal-lifecycle-20261204`. Por eso no se disparó CI
  en el primer corte; la ausencia no equivale a suites fallidas.
- **Corrección:** añadido `.github/workflows/ict3-validation.yml`, con eventos
  `pull_request` y `push` hacia `main`, restauración exacta de ICT2, instalación
  declarada, sintaxis JS, compilación Python y las suites completas pytest y
  unittest. El primer run remoto sí detectó el workflow y falló antes de
  ejecutar tests porque `pytest` no formaba parte de `requirements.txt`.
  `requirements-dev.txt` fija `pytest==8.3.5` y el workflow instala ese archivo.
- **Comprobaciones externas:** el estado combinado está `pending` por ausencia
  de resultados remotos; no hay revisiones, comentarios ni comentarios de
  revisión adicionales.
- **Siguiente paso:** esperar el check remoto corregido y no confundir
  `mergeable_state=clean` con una protección o aprobación remota.

## 2026-12-07 17:30 — Validación integral con ICT2 fijado

- **Objetivo:** ejecutar las cinco validaciones completas del diff no
  comprometido en `SMC3.0.worktrees/ict3-consolidation-20261207`; no modificar
  código ni instalar dependencias.
- **Estado:** `PASS`; el checkout de `motor_smc/fuentes/ict2` existe y su HEAD
  coincide con `f453bf2a9d35997cec774048a7ead25237399ac9`.
- **Entorno:** Python 3.12.16 desde
  `C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0\.venv\Scripts\python.exe`;
  Node v26.13.1. No se instalaron dependencias.
- **Matriz:** `pytest -q`: 222 passed, 0 failed, 0 errors, 0 skipped
  (6.91 s); `unittest discover -v`: 186 tests, OK, 0 failures, 0 errors,
  0 skipped (2.442 s); `python -m compileall -q -f .`: PASS;
  `node --check app.js`: PASS; `git diff --check`: PASS.
- **Clasificación:** no hubo pruebas fallidas que clasificar como regresión,
  preexistentes, runtime o entorno. Pytest emitió una advertencia no fatal
  `Pandas4Warning` en el checkout ICT2, `engine/bias/narrative.py:303`,
  sobre `future.no_silent_downcasting`; no afecta el resultado.
- **Alcance y evidencia:** se validó el árbol actual, incluidos los tests
  presentes sin seguimiento, sin tocar su contenido. `requirements.txt` no
  cambió. Graphify `update .` (binario del checkout vecino) terminó con código
  0, pero informó `No relevant changes; graphify-out left untouched`; la
  allowlist de `.graphifyignore` excluye `docs/`, por lo que el índice no se
  regeneró para estos cambios documentales. No se consultó MT5 ni se afirma
  estado operativo.
- **Siguiente paso:** guardar el handoff breve en Engram; no se requiere
  desbloqueo de ICT2 para repetir las suites en este checkout. Si se necesita
  indexar estos documentos, revisar explícitamente el alcance permitido para
  Graphify sin ampliar la allowlist en esta tarea.

## 2026-12-07 17:24 — Validación del diff combinado ICT3

- **Objetivo:** validar el diff no comprometido sobre `origin/main` en
  `SMC3.0.worktrees/ict3-consolidation-20261207`, sin modificar código ni
  configuración.
- **Estado:** `PARTIAL_ICT2_CHECKOUT_MISSING`; las comprobaciones independientes
  pasan, pero el conjunto completo requiere el checkout fijado de ICT2.
- **Entorno:** Python 3.12.16 del entorno reutilizable
  `C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0\.venv`; Node v26.13.1.
  `requirements.txt` no cambió y no se instalaron dependencias.
- **Comprobaciones PASS:** `python -m compileall -q -f .`; `node --check
  app.js`; `git diff --check origin/main`; lifecycle/replay/causalidad,
  27/27; seguridad/HTTP/UI, 26/26. La suite ejecutable sin el runtime externo
  pasó 183 pruebas (`pytest -q --ignore=test_ict3_link.py -k 'not
  test_future_bars_do_not_change_an_old_snapshot and not
  test_ict3_block_keeps_legacy_ict3_breaks and not
  test_legacy_breaks_keep_their_previous_fields and not
  test_fvg_is_only_available_after_confirmation_and_replay_is_stable and not
  Ict3SchemaTests`).
- **Bloqueo de entorno:** `pytest -q` no pudo recolectar
  `test_ict3_link.py` (`ModuleNotFoundError: No module named 'engine'`); no
  existe `motor_smc/fuentes/ict2/engine` en este worktree ni en el checkout
  vecino. Excluyendo ese módulo, pytest obtuvo 183 PASS, 5 FAIL y 10 ERROR;
  los 15 impedimentos intentan cargar la revisión de ICT2 y terminan en
  `RuntimeError: Falta la revisión de ICT 2.0 indicada en el README.` en
  `ict.py:33`. `unittest discover -v`: 153 casos, 7 errores, por los mismos
  bloqueos de checkout/importación. No hay evidencia de regresión entre las
  183 pruebas ejecutables.
- **Grafo:** Graphify se ejecutó después de esta actualización; el índice del
  worktree se refrescó desde el binario disponible en el checkout vecino.
- **Siguiente paso:** proporcionar el checkout de ICT2 en la revisión fijada
  por README y repetir pytest/unittest completos, incluida la suite de enlace.

## 2026-12-07 — Consolidación documental ICT3 M15

- **Objetivo:** integrar documentación útil de `bd988ae`, `1067101` y las
  notas semanales exclusivas de `cb992fa` sin tocar código, tests, runtime,
  workflows, datasets ni fixtures.
- **Estado:** `PARTIAL_GRAPHIFY_PENDING`.
- **Cambios:** creada la línea base canónica bajo
  `docs/specs/ict3_master/`; añadidos contrato y grafo de memoria, reconciliación
  causal y referencias desde README/AGENTS.
- **Evidencia:** checkout `d6ed98d`; perfil `D1/H4/H1/M15`; modo observe-only;
  18/18 pruebas OOS pasaron y `node --check app.js` terminó sin error.
  `Get-FileHash` comprobó que los tres hashes CSV actuales no coinciden con
  `SHA256SUMS`.
- **Suite integral:** el barrido inició 129 casos; 126 pasaron, mientras 3
  fallaron y 10 quedaron en error porque este worktree no contiene
  `motor_smc/fuentes/ict2` con la identidad Git exigida. No se reinterpretan
  esos resultados como regresiones del producto.
- **Monitoreo semanal importado:** `cb992fa` registra un monitor de
  compatibilidad y una bitácora semanal como propuestas de automatización.
  Los proveedores visibles en esta sesión no exponen esas automatizaciones,
  por lo que no se afirma que los calendarios sigan activos.
- **Grafo:** no hay `.venv` local con Graphify disponible en este worktree; se
  actualizó el grafo fuente, pero `graphify-out/graph.json` no se regeneró.
- **Memoria:** handoff guardado en Engram `msg_Cm5YvXsJ3kQJXGZV6NA45`.
- **Limitaciones:** no se conectó a MT5, no se observó una nueva M15, no se
  validó operación, no se modificaron datos y no se ejecutó la suite completa
  con el motor fijado.
- **Siguiente paso:** restaurar el checkout ICT2 fijado, reproducir la suite,
  regenerar Graphify y reconciliar los hashes o el manifiesto del dataset.

## 2026-12-07 — Registro histórico de monitoreo semanal de `cb992fa`

- **Objetivo documentado:** revisar compatibilidad MT5/Python y resumir
  objetivos ICT3 cada semana, separando `IMPLEMENTED`, `VERIFIED` y
  `OPERATIONAL`.
- **Estado de la fuente:** `RECORDED_NOT_REVALIDATED`.
- **Límite:** las fechas, versiones externas, IDs de automatización y conteos
  Graphify de `cb992fa` no se adoptan como estado vivo. Antes de publicarlos como
  actuales deben contrastarse de nuevo con las fuentes oficiales, el proveedor
  de automatización, el código y el grafo local.
- **Política útil conservada:** un informe semanal cita evidencia existente,
  no ejecuta pruebas ni MT5 por sí solo, no altera código/configuración y
  distingue una automatización programada de una ejecución realmente operada.

## 2026-12-09 13:45 America/Guayaquil — OOS solo marcos autorizados

- **Objetivo:** cerrar el hueco verificable que permitía temporalidades M1/M5
  en el inventario de cobertura OOS.
- **Estado:** `IMPLEMENTED` y `VERIFIED` en el worktree de integración.
- **Cambio integrado:** commit `7cee763` limita los marcos OOS a D1/H4/H1/M15;
  inventario pendiente y cobertura común rechazan marcos no autorizados. La
  normalización a tuplas conserva los marcos si el llamador entrega iteradores.
- **Pruebas:** `python -m pytest test_ict3_oos.py -q` — 20 passed; además
  `python -m unittest -v test_ict3_oos` — 20 tests OK; `git diff --check` pasó.
- **Seguridad:** cambio puro; no accede a MT5/datos ni habilita órdenes. Se
  conserva `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`.
- **Siguiente paso:** continuar M1/M2/M4 en worktrees aislados; integrar sus
  commits solo después de ejecutar sus pruebas sobre la revisión consolidada.

## 2026-12-09 14:27 America/Guayaquil — Integración ICT3 M1–M4

- **Checkout de integración:** `codex/m2-session-integration-20261209`, HEAD
  `ed976a9` antes de este asiento. Cambios aislados, commits locales; no se
  publicó a GitHub, no se conectó a MT5 ni se ejecutaron tareas programadas.
- **M1 — IMPLEMENTADO / BLOQUEADO operacionalmente:** status en el checkout
  real devuelve `SUPERVISOR_OFFLINE`; 8766 no escucha y los PID guardados no
  existen. `ICT3_Server_Supervisor` e `ICT3_Weekend_Reconcile` están habilitadas
  (`Ready`) con último resultado `4294770688`. `-CheckOnly` de PowerShell fue
  bloqueado por la política de ejecución de scripts. No se cambió la política,
  ACL, tareas ni estado del servidor. Sigue vigente el bloqueo ACL ya
  documentado; requiere resolución permitida en Windows antes de arrancar.
- **M2 — PARCIAL:** `pytest tools/london/tests tools/ny/test_export_newyork.py
  tools/tests/test_verify_ict3_history.py -o addopts= -q` — 107 passed. La
  lectura Dukascopy de un día (commit `8e061f0`) solo está implementada offline;
  no se integra aún a `capture_evidence` ni da contexto suficiente para la
  salida ICT completa D1/H4/H1/M15. No hubo red, descarga, captura ni promoción.
- **M3 — IMPLEMENTADO / VERIFICADO offline:** `test_ict3_link.py
  test_ict3_primary_continuity.py test_ict3_m15_only.py test_watchlist_panel.py`
  — 35 passed, 1 skipped; `test_watchlist_panel.py` junto a los contratos de
  chart — 7 passed. `node --check app.js` y `node --check multi_chart.js`
  pasaron. Radar causal M15/FVG y cuatro gráficos OHLC D1/H4/H1/M15 están
  integrados en `642c5fe` y `ed976a9`.
- **M4 — PARCIAL:** verificación offline del archivo existente dio integridad
  PASS, 3.284 archivos y 2.143.909 filas; cobertura PARTIAL y replay INELIGIBLE
  por dos velas H4 Dukascopy abiertas. SHA-256 del manifiesto:
  `caaf8ea7cc9af4aa42524d0c25d79311c260b2dd846c56147e8611b2f105f601`. No se
  cambió el CSV crudo ni se reconstruyó el histórico.
- **Regresión pendiente:** al incluir la suite legada `test_ict3_m15_lifecycle.py`
  junto a la revisión consolidada, 10 casos fallaron por expectativas/API que
  no concuerdan con la continuidad primaria actual; el resto de esa invocación
  pasó. No se modificó ni debilitó el test. La suite actual de enlace causal,
  continuidad primaria y M15-only pasó 35/1. M6 queda abierto hasta reconciliar
  ambos contratos y correr la batería integral en la misma revisión.
- **Seguridad/datos:** se mantiene `OBSERVE_ONLY_NO_ORDER` y
  `entry_authorized=false`. No se actualizó Graphify: su ejecutable permanece
  bloqueado por App Control; el grafo fuente se actualiza abajo.
- **Siguientes pasos a esa hora:** cablear el adaptador Dukascopy con contexto
  completo, resolver el bloqueo del arranque Windows sin bypass y conciliar
  las pruebas del ciclo M15. Los dos primeros puntos se revisaron después en
  los asientos 14:51 y continúan con límites operativos explícitos.

## 2026-12-09 14:51 America/Guayaquil — Adaptador Dukascopy al motor ICT

- **Estado M2:** `IMPLEMENTED` y `VERIFIED` offline en `c7d9fcf` sobre
  `77e7cf8`/`8e061f0`. `run_daily` obtiene las cuatro temporalidades Dukascopy
  hasta el corte UTC, une solo particiones declaradas en el manifiesto y
  comprueba hash, filas, UTC, alineación, OHLC y procedencia. El análisis usa
  `analyze_bars` del ICT fijado y emite resultados completos D1/H4/H1/M15.
- **Pruebas:** suites Londres/NY/verificador `112 passed`; M1 seguridad,
  supervisor, ciclo semanal y OOS `75 passed`; radar/continuidad/FVG/watchlist
  `55 passed, 1 skipped` (una advertencia Pandas4 heredada del motor ICT2).
  `py_compile`, `git diff --check`, `node --check app.js` y
  `node --check multi_chart.js` pasaron. Prueba puntual offline con el archivo
  real y el motor ICT fijado produjo cuatro salidas habilitadas en UTC. La
  captura de evidencia Duka con perfil, frescura y apertura M15 pasó en fixture.
- **Límites:** no se llamó al proveedor real, no se ejecutó captura Londres/NY,
  no hubo promoción, tareas ni publicación. El archivo M4 sigue PARTIAL y el
  replay histórico INELIGIBLE; una salida calculada no convierte ese archivo
  en elegible. M2 aún requiere una sesión controlada y evidencia real de corte.
- **Suite legada:** `test_ict3_m15_lifecycle.py` mantiene 10 expectativas/API
  incompatibles con el contrato consolidado; no se modificó. La suite vigente
  de continuidad causal y M15-only pasó. M6 sigue abierto hasta reconciliar
  ambos conjuntos y aprobar la regresión integral.
- **Operación:** el servidor continúa offline, el preflight PowerShell sigue
  impedido por la política de ejecución y no se cambiaron tareas, ACL ni
  políticas. No se habilitaron órdenes; se mantienen los invariantes de solo
  observación.

## 2026-12-09 15:13 America/Guayaquil — D1 parcial y regresión integral

- **Dukascopy real, solo lectura:** UKOUSD y USOUSD devolvieron D1 vacío,
  H4 con 2 barras cerradas/3 abiertas, H1 con 8/9 y M15 con 33/34 al corte
  `2026-12-09T08:15:00Z`. El motor ICT fijado produjo D1/H4/H1/M15 para ambos.
- **Tratamiento D1:** cuando el proveedor no entrega una vela diaria abierta,
  el adaptador conserva el histórico diario cerrado y sustituye la posible
  fila del día por un marcador UTC con OHLC cero, que el motor excluye como
  vela en formación. La frescura no cuenta ese marcador; `provider_report.json`
  especifica `ARCHIVE_CLOSED_HISTORY_WITH_UTC_BOUNDARY` y el estado del
  proveedor es `PARTIAL`. No se fabrican precios ni se afirma cobertura D1 en
  vivo.
- **Pruebas:** suite completa en el worktree con el motor ICT2 fijado:
  `409 passed, 1 skipped`; queda una advertencia heredada de Pandas4.
  Las pruebas focales del lector/adaptador/certificación también pasan.
- **Estado M6:** verificado offline; no operacional. M1 sigue bloqueado por
  política ACL/PowerShell, y M2 aún necesita captura controlada y promoción.
  M4 permanece con cobertura parcial y replay no elegible. No se arrancaron
  servicios, no se tocaron tareas ni políticas y no se publicaron sesiones.
- **Seguridad:** `OBSERVE_ONLY_NO_ORDER`; `entry_authorized=false`.
- **Trazabilidad:** `docs/AI_MEMORY_GRAPH.md` quedó actualizado. Graphify no se
  regeneró: el ejecutable no existe en este worktree aislado y previamente
  Windows App Control bloqueó su ejecución en el checkout principal. No se
  eludió esa política. Se guardará el handoff de este avance en Engram.

## 2026-12-09 17:21 America/Guayaquil — Revisión actual M1

- `server_lifecycle.py status` volvió a informar `SUPERVISOR_OFFLINE`, puerto
  8766 cerrado, PID de supervisor/worker obsoletos y canal de administración
  no disponible (`WinError 2`). La última lectura de tareas muestra ambas
  habilitadas; `ICT3_Server_Supervisor` terminó con código 1 y
  `ICT3_Weekend_Reconcile` con código 0.
- `runtime/ict3-server-lifecycle/supervisor.log` registra en el último intento
  que el worker terminó con código 0 y la recuperación falló porque no obtuvo
  respuesta HTTP de salud (`None`). El código exige revisión, identidad,
  cuenta DEMO conectada y guardas observe-only antes de declarar listo; no se
  relajó esa validación.
- La política local sigue bloqueando el preflight PowerShell. No se reiniciaron
  procesos ni tareas, no se modificaron ACL/políticas y no se abrieron órdenes.
  M1 queda parcial/bloqueado a la espera de un arranque verificable bajo las
  restricciones del propietario.

## 2026-12-09 17:26 America/Guayaquil — Revalidación del preflight M1

- `Get-ExecutionPolicy -List` informa `RemoteSigned` en LocalMachine, sin
  políticas de proceso/usuario/máquina. La tarea apunta al script local sin
  firma y sin `Zone.Identifier`; el parser AST no encuentra errores.
- Ejecutado el modo estrictamente de solo lectura
  `ict3_windows_startup_gate.ps1 -Mode Supervisor -CheckOnly`: devuelve
  `Normal`, código 0. Esta rama solo calcula la decisión de horario y retorna;
  no inicia worker ni crea archivos. Se corrige el dato operativo anterior:
  este preflight ya no aparece bloqueado en el estado actual.
- La certificación M1 sigue parcial: terminal64 no está ejecutándose, puerto
  8766 sigue cerrado, el supervisor reportó código 1 y su log anterior registró
  falta de respuesta HTTP. `-CheckOnly` no prueba ACL, conexión DEMO ni salud.
  No se activó el modo Supervisor, no se inició MetaTrader ni se modificaron
  tareas o políticas. Próximo paso: resolver/verificar el arranque de cuenta y
  ACL por un camino permitido antes de activar.

## 2026-12-09 17:40 America/Guayaquil — M1 operativo en sesión actual

- **Causa localizada:** la puerta real falló en PowerShell porque asignaba a
  `$home`, alias reservado de `$HOME`, y salía antes de invocar el punto de
  entrada. Se corrigió el nombre a `$pythonHome` en el script del checkout
  operativo; el worktree integrado ya contenía esa corrección en `7ac2cbd`.
- **Cuenta:** se abrió MetaTrader 5; la ventana confirmó `MetaQuotes-Demo`.
  `diario.verify_account` verificó conexión, coincidencia del login/servidor
  autorizados y `ACCOUNT_TRADE_MODE_DEMO`. No se mostraron identificadores.
- **Arranque/salud:** parser PowerShell 0 errores; `-CheckOnly` devolvió
  `Normal`/0; la puerta real terminó 0. `server_lifecycle.py status` confirmó
  `RUNNING`, listener 8766, worker listo, revisión coincidente,
  `HEALTHY`, `mt5_connected=true`, `engine=LIVE`,
  `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`. Cinco sondeos espaciados
  5 segundos dieron el mismo estado saludable.
- **Pruebas:** cuatro suites focales de M1 en el checkout operativo:
  `50 passed, 2 skipped`.
- **Alcance pendiente:** M1 está operativo en esta sesión. No se verificó un
  nuevo logon/reinicio, rollback ni recuperación inducida. Las tareas siguen
  habilitadas y conservan `LastTaskResult=1` (supervisor, intento anterior) y
  `0` (reconciliación); no se modificaron ni reiniciaron. No se tocaron ACL ni
  políticas y no se emitieron órdenes. El checkout principal ya tenía cambios
  ajenos; solo se corrigió la variable de la puerta y no se hizo commit allí.
- **Trazabilidad:** plan, bitácora y grafo fuente actualizados; Graphify no se
  regeneró por ausencia/bloqueo ya documentado. Engram recibe el handoff.
