# Bitácora IA — SMC 3.0

## 2026-12-11 — Revisión documental acotada M4/B4

- **Estado:** PARTIAL; no se certifica el paquete Demo como B4. El archivo
  principal permanece en **0/1.032** segmentos aceptados.
- **Base:** se reutilizó el handoff M4 guardado en Engram. Checkout aislado
  actual `6dd8c7f578047171454886a149c88bf89b539202`; el paquete separado, el
  fixture de frontera y el archivo histórico no están presentes aquí, por lo
  que no se repitió su verificación byte a byte ni la prueba del motor.
- **Evidencia previa reutilizada:** paquete commit
  `50c7d138de7acef7c162a36b755af7ae08a34b57`; hashes de manifest y cuatro CSV
  concordantes tras normalizar LF/CRLF; API documenta timestamps UTC. La
  diferencia del exporter persiste: manifest 10.268 bytes / SHA
  `ad13e5b64db670ba1d03778ef02fd1f40e45a0bea9b2d86e511bbdd0dd1d3da3`, blob
  Git 10.265 bytes / SHA
  `4af26545e535df2e116ffb7cd3666a07c08928133f675974ec1a86b3c0151e9b`.
  En el corte 08:15Z hubo 40 velas nominalmente cerradas por TF; M15 08:00Z,
  cierre 1.08189 aceptado, apertura en corte excluida; gaps D1=8, H4=1,
  H1/M15=0 sin calendario versionado.
- **Uso permitido:** fixture aislado de frontera de reloj codificado solamente;
  no B4, estrategia, replay, live, M2 ni gráficos certificados.
- **Siguiente prueba exacta:** obtener un recibo autoritativo que vincule el
  exportador exacto con la corrida/CSV y especifique el calendario versionado
  MetaQuotes-Demo para clasificar esos gaps. Mantener 0/1.032 hasta entonces.
- **Límites de cierre:** no se cambiaron datos ni código y no se descargó
  histórico. Graphify no se pudo ejecutar: este checkout no tiene
  `.venv/Scripts/graphify.exe`; el grafo fuente sí quedó actualizado. No declarar
  certificación ni regeneración del índice.

Registrar cada cierre documental o técnico con estado, evidencia, límites y
siguiente paso. Fechas y horas en America/Guayaquil.

## 2026-12-09 — Consolidación documental y plan único

- **Estado:** PARTIAL_GRAPHIFY_PENDING. Revisión base `28d16fdadca5ad363ef2070cb3b24c319982c49c`; reorganización exclusivamente documental, sin modificar motor, runtime, datos, snapshots, tareas programadas ni órdenes.
- **Cambios:** carpeta canónica `docs/ict3/`, plan único de 12 objetivos; seis especificaciones centralizadas, rutas anteriores redirigidas. Planes Hermes y registros de fase anteriores retirados de la cola activa, evidencia original enlazada por commit. README, AGENTS y grafo fuente alineados.
- **Evidencia:** PR #2 fusionado 07-12 22:49:53Z, HEAD 9d34da4e4a629da7ae53d2ea76bde83fa18ed9d0; [CI success](https://github.com/vjack666/SMC3.0/actions/runs/47937511753). Londres 09-12 PASS técnico, 31/33 y 190 archivos declarados verificados; NY latest 01-12. No reejecución de tests, acceso a 8766 ni rehash integral.
- **Siguiente paso:** certificar 8766 y catálogo MT5, UKOUSD/USOUSD, snapshot NY nuevo, política de cobertura, OHLC/gráficos, macro y restricción OOS M5/M1. Regenerar Graphify local y comprobar handoff Engram antes de cierre integral.

## 2026-12-08 — Revalidación operativa MT5 DEMO en el checkout de certificación

- **Estado:** `PARTIAL / NO-GO`; no se habilita publicación canónica.
- **Terminal activo:** `MetaQuotes-Demo`, modo `DEMO`, build 6380, conectado.
  La comprobación fue de solo lectura (`terminal_info`, `account_info`,
  catálogo y velas); no se enviaron órdenes ni se reinició MT5.
- **Catálogo y resolución:** el catálogo ICT3 contiene exactamente 33
  instrumentos. El terminal expuso 13.166 símbolos; `run_daily._resolve_symbols`
  resolvió 31/33: `GER30→DE40`, `NDX100→USTEC` y `SPX500→US500`, cada uno con
  su descripción de índice exacta. `ict.read_bars` leyó 551 velas M15 para los
  tres alias, confirmando que el mapa broker se propaga al lector.
- **Bloqueo de contratos:** `UKOUSD` y `USOUSD` permanecen
  `UNAVAILABLE` con razón `SYMBOL_MISSING_VERIFIED_BROKER_MAPPING`. No existe
  símbolo directo ni alias contractual explícito; la búsqueda del catálogo solo
  encontró acciones, ETF/ETN y otros valores relacionados, no un contrato Brent
  o WTI equivalente. `ict.read_bars` rechaza ambos sin mapa, sin inventar una
  equivalencia.
- **Identidad de configuración:** este checkout no tiene `data/cuenta.json`.
  La configuración vecina conserva `FundedNext-Server 3` y no coincide con el
  terminal DEMO activo. Se usaron ajustes efímeros en memoria únicamente para
  las comprobaciones anteriores; no se copiaron credenciales ni se modificó la
  cuenta. La ejecución controlada de `run_daily --no-publish` quedó bloqueada
  con `Falta configurar data/cuenta.json`; para una captura real hace falta una
  configuración DEMO revisada por el operador.
- **Pruebas focalizadas:** `tools/london/tests/test_session_certification.py`
  y `test_failure_modes.py`: 25 aprobadas.
- **Siguiente paso:** resolver la identidad de configuración bajo el usuario
  operador y repetir la captura observe-only; hasta entonces, conservar 31/33,
  `UKOUSD`/`USOUSD` como `UNAVAILABLE` y la publicación bloqueada.

## 2026-12-08 14:05 — Reparación candidata y auditoría independiente

- **Estado:** `READY_FOR_REVIEW`, producción `NO-GO`. La rama añade un certificador común para Londres 08:15/08:30 y Nueva York 08:15, un lector que falla cerrado y un plan DST para Windows. `latest.json` no se cambió.
- **MT5:** el modo DEMO se exige en la conexión de sesión. Solo se permiten `GER30→DE40`, `NDX100→USTEC` y `SPX500→US500`, ligados a la descripción exacta de la cuenta. `UKOUSD` y `USOUSD` siguen `UNAVAILABLE`.
- **Publicación:** se verifica el inventario completo, todos los hashes, evidencia observe-only por instrumento, manifiesto fijado en `main` y `verified_at_utc` dentro de la ventana. Los commits usan un índice temporal y un fallo de transporte no adelanta el checkout. La prueba con repositorio Git aislado pasó.
- **Pruebas:** `pytest -q -rs` dio `262 passed, 1 warning`; `unittest discover -q` dio 186 aprobadas. El warning proviene de Pandas4 en ICT2. Sintaxis JavaScript, compilación Python y `git diff --check` pasaron.
- **Lectura remota:** contra `25ec6a3d242f1c85faa2581b746c2b62f2edd004`, las tres ventanas devolvieron `CANONICAL_BLOCKED` y `advance_gpt=false`, como corresponde a los punteros históricos y a la recuperación 31/33.
- **Auditoría:** se corrigieron el resolver inexistente y el error de sanitización del CLI. Graphify local se actualizó. Las seis tareas temporales de auditoría fueron retiradas y su ausencia se comprobó. No se enviaron órdenes, no se usó una cuenta REAL, no se reinició MT5 y no se publicó producción.

## 2026-12-08 — Certificación de los snapshots de Londres y Nueva York

- **Estado operativo:** `PARTIAL`. La publicación canónica de ambos mercados
  sigue bloqueada hasta comprobar 33 de 33 instrumentos frescos, publicación
  verificada y lectura GPT en las dos sesiones.
- **Base auditada:** `main` remoto y `reports/ict3-partial-20261208` apuntaban a
  `25ec6a3d242f1c85faa2581b746c2b62f2edd004`. El `main` del checkout en el
  Escritorio apuntaba al commit hermano `081cdf9` y quedó intacto. La rama de
  reparación parte de `main` remoto.
- **Integridad remota:** el archivo de GitHub del commit inmutable contenía
  exactamente los 192 archivos listados de Londres y los 193 de Nueva York,
  más sus respectivos manifiestos. Coincidieron el tamaño y SHA-256 de cada
  entrada con bytes normalizados a LF. Los SHA-256 de los manifiestos fueron
  `2a2a10a0e2b2d0a63a057c444368ef382e1e15b5b097aa6df57edf5d1c838b12` y
  `8b4f6217fb899b89c752507d0c4e37eda9e6efd8e66a18b481a2e58bcaac3104`.
  El commit conserva los blobs de ambos `latest.json` de su padre. Los punteros
  seguían en Londres 2026-12-02 y Nueva York 2026-12-01. Londres registraba
  validación estructural `PASS` con 31 exportados. Nueva York registraba
  `PARTIAL` y `publishable=false` con 31 exportados.
- **Catálogo MT5 DEMO:** el 8-dic a las 11:07, `MetaQuotes-Demo` conectado, modo
  `DEMO`, build 6380, devolvió 13.166 símbolos y `Terminal: Not found` (`-4`)
  para `UKOUSD` y `USOUSD`. Las búsquedas por nombres, descripciones, grupos
  y especificaciones de contrato encontraron acciones, ETF y ETN, sin un
  contrato Brent o WTI equivalente. Se conserva `UNAVAILABLE` para ambos.
- **Automatización instalada:** las dos tareas de Londres estaban habilitadas
  y su última ejecución devolvió `1`. El registro de 08:15 mostraba un primer
  disparo prematuro y un segundo intento sin publicación por problemas de
  frescura/disponibilidad. La tarea de 08:30 apuntaba a un archivo ausente.
  No había tarea de captura de Nueva York en Windows. La automatización
  existente de las 09:00 Ecuador era un monitor, posterior a la lectura
  prevista de Nueva York a las 08:30 de su mercado. Se conservaron las tareas
  existentes y no se reinició MT5. Durante la auditoría, una simulación de
  registro creó seis tareas temporales `ICT3_Session_*` del checkout aislado.
  El auditor verificó estado `Ready`, retiró las seis y comprobó que habían
  desaparecido. Una consulta posterior confirmó las dos tareas de Londres
  originales con las mismas horas y códigos de salida.
- **Horarios de la reparación:** en `Europe/London`, cortes 08:15 y 08:30,
  captura a las 08:20 y 08:35 y lectura a las 08:40. En `America/New_York`,
  corte 08:15, captura 08:16 y lectura 08:30. El despachador calcula el día
  de mercado y registra la hora equivalente en `America/Guayaquil`. El
  registro de Windows presenta un plan al ejecutarse sin `-Register`.
  Londres 08:30 usa `latest_0830.json`; el puntero de 08:15 conserva su ruta.
- **Lectura remota de control:** el lector consultó el SHA remoto auditado
  para ambas sesiones del 8-dic y devolvió `CANONICAL_BLOCKED` con
  `advance_gpt=false`. El resultado es verificable sin arrancar MT5 ni
  escribir en GitHub.
- **Base reproducida:** con Windows, Python 3.12.16, pytest 8.3.5 e ICT2
  `f453bf2a9d35997cec774048a7ead25237399ac9`, `python -m pytest -q -rs` dio
  222 aprobadas (186 en raíz y 36 en `tools/london`) y `python -m unittest
  discover -q` dio 186 aprobadas. Coinciden con el job remoto
  `147598808859` del run `48100673476`. El dato anterior de 376 aprobadas
  y 7 omitidas carece de un log, comando y lista de casos verificables para
  ese mismo árbol. La colección en el `main` local también reunió 222 casos.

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

## 2026-12-10 — Reconciliación local del PR #3 con main

- **Estado:** merge local resuelto y suites de Londres verificadas; sin publicación ni activación.
- **Integración:** se incorporó `main` remoto `5b2a882` en el checkout del PR #3 (`75c1d992`). Los dos conflictos documentales (`BITACORA_IA.md` y `OPERACION_LONDRES.md`) se resolvieron preservando el registro histórico de ambos lados y diferenciando la evidencia del 9 de diciembre de la observación operativa actual. El snapshot Londres importado permanece como evidencia histórica, no como nueva validación.
- **Verificación:** `python -m pytest -q tools/london` — 77 passed; `git diff --cached --check` limpio; sin marcadores de conflicto restantes.
- **Límites:** este resultado está solo en el checkout local del PR. No se empujó ni fusionó en GitHub. El merge de `main` incorpora un cambio documental amplio y el snapshot histórico de Londres; no convierte Nueva York, cobertura 33/33 y 132/132, hashes/frescura, recuperación/idempotencia, rechazo GPT, publicación/lectura remota ni recurrencia 10/10 en criterios certificados. Las seis tareas programadas siguen deshabilitadas; no se activó GitHub Actions.
- **Siguiente paso:** revisar el diff local del PR y obtener aprobación técnica para publicar el merge. Después completar certificación y ventana de recurrencia antes de marcar Módulo 2 como completo.

## 2026-12-10 09:52 Ecuador — Merge local PR #3 con integración Dukascopy

- **Estado:** candidato local integrado y verificado por suites focalizadas; Módulo 2 permanece `PARTIAL / NO-GO` operativo.
- **Integración:** se combinaron el merge local de PR #3 (`ed9f4a3`, incluye main `5b2a882`) y la implementación M2 Dukascopy (`cb07ef3`) en este checkout. Se resolvieron conflictos de `export_london.py`, `publish_london.py`, `registrar_sesiones.ps1`, `run_daily.py`, `session_certification.py` y sus tests, tomando la versión del pipeline compartido con routing por proveedor y preservando la documentación consolidada del PR.
- **Verificación del árbol combinado:** `pytest -q tools/london/tests tools/ny/test_export_newyork.py` finalizó con código 0; `compileall -q tools/london tools/ny` finalizó con código 0; `git diff --cached --check` limpio; no quedan marcadores de conflicto.
- **Límite:** el candidato está solo en el worktree local del PR. No hubo push, Actions, publicación remota, activación de tareas ni órdenes. Este worktree aislado no contiene `data/cuenta.json`, por lo que no se pudo capturar el catálogo integral desde MT5.
- **Criterios aún pendientes:** 33/33 instrumentos y 132/132 series de una sesión operativa, evidencia nueva de Nueva York, publicación y lectura remota, tolerancia live ante caída de MT5/Dukascopy/GitHub, no duplicación de tareas activas y recurrencia 10/10.
- **Siguiente paso:** revisar el diff combinado candidato y hacer una captura DEMO de cada sesión en sus ventanas desde el checkout operativo con configuración ya presente; no activar publicación remota hasta superar esas comprobaciones.

## 2026-12-10 10:34 Ecuador — Correcciones detectadas por diagnóstico MT5+proveedores

- **Estado:** `IMPLEMENTED_PARTIAL`; ambas sesiones tienen cobertura diagnóstica completa, no captura canónica.
- **Causa corregida:** `run_session` leía la resolución desde una clave sin sufijo `.json`, por lo que el motor ICT recibía un mapa de broker vacío. La certificación además rechazaba `DE40`, `USTEC` y `US500` aunque los aliases estaban verificados. Se añadió extracción del artefacto exacto y allowlist de aliases account-scoped para los tres contratos aprobados.
- **Reloj corregido:** las muestras MT5 consecutivas podían caer en el mismo segundo. El capturador ahora espera un segundo del sistema distinto; la certificación acepta un epoch de último tick igual si la hora de muestra avanzó y el reloj del broker no retrocedió.
- **Evidencia real de solo lectura:** en el checkout candidato, usando la configuración `MetaQuotes-Demo` del checkout operativo sin copiar credenciales, Nueva York y Londres 08:15 produjeron diagnósticos separados del 10-dic con `coverage_status=FULL`, 33/33 símbolos, 132/132 símbolo-marco, `structural_validation=true`, `broker_clock=true`, `observe_only=true`, y sin símbolos faltantes. En ambos `live_capture=false`, `advance_gpt=false`, porque se usó `no_publish` fuera de la ventana; no movieron `latest.json` ni se publicaron como canónicos.
- **Pruebas del candidato:** `pytest -q tools/london/tests tools/ny/test_export_newyork.py` código 0; `compileall -q tools/london tools/ny` código 0; `git diff --check` código 0.
- **Pendiente:** captura dentro de la ventana con `kind=LIVE`, promoción/lectura remota de Londres y NY, recuperación bajo fallas reales y 10/10 sesiones. El PR actualizado a `43cfae2` aún no incluye estas dos últimas correcciones; publicarlas en la rama del PR y repetir CI antes de cualquier merge.

## 2026-12-10 10:38 Ecuador — Auditoría M2 postintegración y rechazo de latest obsoleto

- **Estado:** `PARTIAL / NO-GO`; candidato PR #3 abierto y mergeable en HEAD `417666b`, CI run 11 success.
- **Cobertura diagnóstica local:** Londres 08:15 y Nueva York 08:15, 10-dic, cada una generó `LOCAL_DIAGNOSTIC`, `coverage_status=FULL`, 33 símbolos verificados y 132 series; estructura e inventario PASS, `broker_clock=true`, observe-only y cero símbolos faltantes. Ambas tienen `live_capture=false` por ser `no_publish` fuera de la ventana; `advance_gpt=false`; no son candidatas a `latest` ni snapshots remotos.
- **Rechazo GPT remoto:** `publish_london.certify_latest` consultó main para el 10-dic en ambas sesiones; Londres y Nueva York devolvieron `CANONICAL_BLOCKED`, `advance_gpt=false`, error `latest remoto no certifica la sesión solicitada`. latest remoto observado sigue Londres 09-dic y Nueva York 01-dic.
- **Verificación de código:** `pytest -q tools/london/tests tools/ny/test_export_newyork.py`, `compileall -q tools/london tools/ny` y `git diff --check` finalizaron con código 0 tras corregir el mapa de aliases y el muestreo del reloj. GitHub Actions run 11 completó node, compileall, pytest y unittest con success.
- **Límites vigentes:** no captura canónica en ventana, no nueva promoción/lectura remota, no fallo real de proveedor reproducido desde una tarea recurrente y no 10/10. Las tareas Windows continúan deshabilitadas; no se publicó el snapshot diagnóstico.
- **Siguiente paso:** ejecutar canarios LIVE de Londres y NY en ventanas reales desde el checkout operativo; después observar recuperación y lectura remota y acumular 10/10 antes de activar recurrencia permanente o cerrar M2.
## 2026-12-10 10:41 Ecuador — Continuación M2 / CI del HEAD vigente

- **Estado:** `PARTIAL / NO-GO`; PR #3 sigue abierto, mergeable y sin fusionar, HEAD `fcb7d0a9f74cc9d99cfdd61c3c3fe68093c48ea7`.
- **CI y PR:** Actions run 12 (`48583086039`) sobre HEAD vigente terminó `success`. La descripción del PR se actualizó con commit, evidencia y gates pendientes.
- **Estado Windows:** tareas de captura/lectura consultadas permanecen deshabilitadas (`Ready`); supervisor aparece `Running`. No se activó ninguna tarea.
- **Evidencia conservada:** los diagnósticos read-only del 10-dic para Londres y NY son FULL 33/33 y 132/132, pero fuera de ventana y `no_publish`; no equivalen a captura canónica. Los lectores remotos rechazaron latest antiguo para ambas sesiones (`CANONICAL_BLOCKED`, `advance_gpt=false`).
- **Limitaciones:** aún faltan capturas `LIVE_CURRENT_SESSION` en ventana, promoción/lectura remota positiva, fallos live recuperados y recurrencia 10/10 durante cinco días laborables. No fusionar ni habilitar la recurrencia.
- **Siguiente paso:** ejecutar canarios DEMO en las ventanas de mercado y verificar publicación/lectura por sesión; después probar recuperación y completar 10/10.
## 2026-12-10 11:00 Ecuador — M2 aislamiento de runtime, configuración y datos

- **Estado:** `PARTIAL / NO-GO`; PR #3 se fusionó en `main` como merge commit `105f2c985a57316bc3622e8ccf3480c65f1c6980`. Actions run 13 pasó en el HEAD de PR `a2745bf`.
- **Bloqueo encontrado antes del canario:** la raíz operativa local está en la rama `report/bloqueos-gpt-20261209`, con numerosos cambios ajenos no comprometidos. El publicador exige que el HEAD del repositorio de salida coincida con `main` remoto; por ello esa raíz no puede servir para una publicación segura. Las tareas inicialmente apuntaban además a un checkout M2 antiguo sin cuenta configurada.
- **Corrección candidata:** se separa `repo` (checkout limpio para artefactos/Git), `engine_root` (código revisado), `ICT3_ACCOUNT_CONFIG` (ruta externa al JSON de cuenta) y `ICT3_DUKASCOPY_ARCHIVE` (archivo histórico externo). El dispatcher acepta `--account-config` y `--archive-root`; no copia ni imprime credenciales.
- **Plan alineado:** `00_PLAN_TRABAJO_ICT3.md` y `MASTER_SPEC.md` reconocen MT5 para 31 instrumentos y Dukascopy solo para UKOUSD/USOUSD. `IMPLEMENTATION_STATUS.md` distingue implementación, diagnóstico local y validación live pendiente.
- **Pruebas focalizadas de la candidata:** `pytest -q -o addopts='' tools/london/tests tools/ny/test_export_newyork.py` — 109 passed; `compileall` y `git diff --check` finalizaron con código 0.
- **Tareas:** las seis tareas de sesión siguen deshabilitadas. No se publicó ni se habilitó un canario. El cambio de acciones previo todavía apuntaba a la raíz operativa sucia; debe sustituirse por un checkout runtime limpio de `main` con las rutas externas anteriores.
- **Siguiente paso:** publicar seguimiento en PR y obtener CI; crear/adjuntar checkout runtime limpio en merge commit vigente; actualizar acciones de tarea manteniéndolas deshabilitadas; revisar el plan final y activar solo las ventanas requeridas para iniciar el canario LIVE.
## 2026-12-10 11:18 Ecuador — Canarios M2 programados

- **Estado:** `IN_PROGRESS / PARTIAL`; no se acredita aún ningún ciclo live ni se declara 10/10.
- **Integración:** PR #4 se fusionó en `main` como `e4cca4793febc282f4c9d110de7f82bbcdef2459`. Actions run 17 success. El checkout runtime limpio adjunto al chat está en ese mismo HEAD.
- **Preflight del runtime:** `export_london.load_engine(runtime)` importó motor revision `f453bf2a9d35997cec774048a7ead25237399ac9`, perfil D1/H4/H1/M15, catálogo de 33; leyó la ruta externa de configuración como `MetaQuotes-Demo` sin imprimir login; archivo histórico externo presente (3284 CSV). No inicializó MT5 ni publicó.
- **GitHub:** credential helper disponible; `git push --dry-run` a rama de prueba pasó y no creó ref. Rulesets remotos consultados: vacío; API de protección clásica devolvió 403 para la integración, por lo que el primer canario deberá confirmar escritura a main.
- **Tareas activadas:** cuatro tareas: captura/lectura Londres 08:15 y captura/lectura NY 08:15. Todas apuntan al dispatcher y checkout runtime limpio `e4cca47`, configuración y archivo histórico externos, logs locales. Siguiente disparo listado: viernes 11-12. Las dos tareas Londres 08:30, las tareas legacy y cualquier otro publicador de sesiones siguen deshabilitados; no hay duplicados activos.
- **Disponibilidad observada:** sesión Windows de `v_jac` activa en consola. El plan de energía reporta suspensión AC/DC deshabilitada (timeout cero); no se cambió política de energía. Los triggers duplicados de DST pasan por el gate IANA y el disparo fuera de la ventana debe ser no-op.
- **Pruebas:** en PR #4, 109 pytest pass; compileall y diff check pass. El run 17 de CI sobre el merge commit terminó success.
- **Siguiente paso:** observar los logs del 11-12 para ambos cortes; exigir `LIVE_CURRENT_SESSION`, 33/33, 132/132, frescura, velas cerradas, hashes, promoción y lectura remota antes de contar sesiones. Si una falla, registrar su estado y recuperación sin mover latest.

## 2026-12-10 11:23 Ecuador — Revalidación previa de tareas y punteros M2

- **Estado:** `PARTIAL / NO-GO`; no hay ejecución de sesión contabilizable. Esta comprobación read-only no ejecutó capturas, publicación ni lectura del runtime.
- **Tareas:** las cuatro tareas 08:15 de captura/lectura Londres y Nueva York están `Enabled=true`; Scheduler informa `HAS_NOT_RUN` (`LastTaskResult=267011`). Los cuatro comandos apuntan a `tools/london/session_dispatch.py` del runtime, con configuración de cuenta y archivo Dukascopy externos. Los logs de fase no contienen resultados live.
- **Ventanas válidas de invierno, viernes 11-12 (Ecuador):** Londres captura/lectura 03:20/03:40; Nueva York 08:16/08:30. Cada tarea conserva los dos disparadores estacionales; el despachador filtra la ocurrencia que no coincida con su zona IANA.
- **GitHub main:** Londres latest `2026-12-09`, `VALIDATED`, 190 archivos; Nueva York latest `2026-12-01`, `VALIDATED`, 202 archivos. Sin punteros nuevos ni lectura positiva.
- **Corrección documental:** `OPERACION_LONDRES.md` ya no afirma que las cuatro tareas sigan deshabilitadas; separa el diagnóstico histórico del 8-12 del estado comprobado el 10-12.
- **Limitaciones:** esta consulta no vuelve a comprobar disponibilidad de Windows/MT5 en las ventanas y no demuestra recuperación ante fallos. No inferir certificación por tareas habilitadas.
- **Prueba offline de recuperación/idempotencia:** suite focalizada de modos de fallo, idempotencia, fallo Dukascopy, push fallido con HEAD/index preservados y reintento, rechazo de runner parcial/de recuperación y promoción exacta en reintento: `13 passed`. Estos casos usan mocks/temporales; no simulan una caída real de MT5, Dukascopy o GitHub durante la ventana.
- **Siguiente paso:** antes del primer corte, revalidar sesión interactiva, energía y feed; luego exigir `LIVE_CURRENT_SESSION`, 33/33 y 132/132, frescura, velas cerradas, hashes, publicación remota y lectura positiva para contar cada sesión.

## 2026-12-10 11:31 Ecuador — Alineación final del runtime para el canario

- **Estado:** `PARTIAL / NO-GO`; no se observó ninguna ejecución live. PR #6 ya se integró como `03f2cce33cf010f49871bf6d008da33c543872a0`; el worktree runtime que usan las cuatro tareas estaba aún en `e5b7ff43` y no coincidiría con la revisión remota exigida para publicar.
- **Acción correctiva:** se hizo `fetch` de `origin/main` y se dejó el worktree runtime limpio, detached y exactamente en `03f2cce33cf010f49871bf6d008da33c543872a0`. Se verificó que las cuatro acciones de Scheduler contienen la ruta del mismo worktree y que siguen habilitadas.
- **Preflight read-only reproducible:** `export_london.load_engine(runtime)` importó revisión del motor `f453bf2a9d35997cec774048a7ead25237399ac9`, perfil D1/H4/H1/M15, catálogo 33; rutas 31 MT5 y 2 Dukascopy; la configuración externa identifica `MetaQuotes-Demo`; el archivo Dukascopy existe con 3284 CSV. `mt5_initialized=false`, `published=false`.
- **Evidencia restante:** Scheduler `HAS_NOT_RUN`, latest remotos aún Londres 2026-12-09 (190 archivos) y NY 2026-12-01 (202); la nueva revisión habilita la condición de sincronía previa, pero no cuenta sesiones hasta que capture, publique y lea artefactos canónicos frescos.
- **Siguiente paso:** observar las ventanas válidas del 11-12 y comprobar artefactos y lectura positiva de ambas sesiones; si PRs de documentación vuelven a avanzar `main`, alinear el runtime antes de la captura.

## 2026-12-10 11:40 Ecuador — Revisión read-only de feed MT5

- **Estado:** `PARTIAL / NO-GO`; el primer disparo sigue pendiente para el 11-12. Tareas `HAS_NOT_RUN`; no hubo snapshot ni publicación.
- **Comprobación del terminal:** conexión Python de solo lectura `connected=true`, terminal conectado a `MetaQuotes-Demo`. Usando `resolve_session_mt5_symbol` sin llamar `symbol_select`, se resolvieron 31/31 instrumentos asignados a MT5 y `symbol_info_tick` devolvió tick para 31/31. UKOUSD/USOUSD permanecen en la ruta Dukascopy explícita.
- **Límites:** comprobación puntual del 10-12 fuera de los cortes, sin recoger OHLC ni clasificar la frescura según el cutoff de sesión. No sustituye el snapshot `LIVE_CURRENT_SESSION`, ni certifica barras cerradas, 132 series o continuidad de conexión mañana. MT5 se cerró con `shutdown`; sin captura, publicación u órdenes.
- **Runtime:** worktree limpio, detached y alineado con `origin/main` en `a720a92`; las cuatro acciones habilitadas siguen apuntando a esa ruta. Londres latest 9-dic y NY latest 1-dic; el gate remoto para fecha 10-dic bloquea ambos (`advance_gpt=false`).
- **Siguiente paso:** comprobar conectividad y estado de Scheduler dentro de cada ventana; contar solo si manifest/hash/frescura/cierre de vela/cobertura, latest remoto y lectura positiva concuerdan para la fecha actual.
## 2026-12-11 — Cierre de implementación candidato M3–M6 / ICT-06/07

- **Worktree aislado:** `codex/ict3-06-07-20261211`, base `6dd8c7f578047171454886a149c88bf89b539202`. Sin producción/runtime, MT5, cuenta, tareas, publicaciones ni órdenes.
- **M3:** captura única D1/H4/H1/M15, validación causal fail-closed, sidecars y cuatro charts deterministas. Identidad incluye servidor/contrato/revisiones/corte/datos y excluye credenciales. Import del pin no pierde el paquete `tools` ya cargado. PNG indica `NO CERTIFICADO` con gaps/calendario pendiente. 43 pruebas focales pass.
- **M4/B4:** archivo principal conserva 0/1.032 segmentos aceptados. Paquete MetaQuotes-Demo separado sigue siendo solo fixture de frontera; el recibo que pruebe exportador/CSV y el calendario versionado del servidor faltan. No hay certificación B4 ni replay de estrategia aceptado.
- **M5:** fixture sintético compara prefijos distintos más sucesor y usa entry points de captura/export/render con ICT2 fijado; 4 pruebas pass. No es dato de mercado ni evidencia live.
- **M6:** resolución individual por contrato, aviso de cambio de fuente deduplicado, continuidad con cobertura parcial, UTC raw y gate de procedencia API/hash por proveedor. E2E local recorre servicio `/api/market`, `readMarket`/`loadChart`, calentamiento/histórico, marcadores nuevos y recarga; 48 pruebas focales pass. Harness Node, sin navegador headless/dependencias nuevas.
- **Regresión:** `pytest -q` = 345 passed, 1 warning informativa de Pandas4 del pin ICT2, sin módulos excluidos. El pin `f453bf2a9d35997cec774048a7ead25237399ac9` se enlazó temporalmente solo dentro del worktree; el enlace se eliminó al terminar. `test_ict3_link.py` conserva ambos paths `tools` sin recargar módulos. `node --check`, E2E UI Node, transición JS, `py_compile`, compileall de M3 y `git diff --check`: pass.
- **Estado:** IMPLEMENTADO y verificado en software offline; no LIVE/OPERATIONAL/PUBLISHED. ICT-06/07 quedan pendientes de captura/certificación en ventana real; M2 conserva su propio criterio 10/10 y no recibe crédito de fixtures. Salud 8766 anteriormente no confirmada. Reporte detallado: `docs/ict3/REPORTE_CIERRE_CANDIDATO_M3_M6_ICT06_07_20261211.md`.
- **Siguiente paso:** reunir recibo y calendario B4; validar una captura real autorizada con concordancia motor/sidecars/manifest/charts y gates UTC/hash; después, en ventana segura, verificar rollback y health/runtime antes de cualquier despliegue autorizado.
- **Coordinación M2 (11-dic 17:46 UTC):** M2 informó promoción aislada de `dukascopy_session.py` (SHA-256 `d9f91facc58797d5db688695f0ccd2d8b7382c03b5f7c6dfc37acdd1f2cf853f`; rollback `d0215801d7096af67f89f740f15da983c3b7b25b323fca9da74195f373b313b1`). Preflight de imports pasó con MT5 bloqueado; sin captura/publicación activa ni cambios de tareas; 0/10. M2 conserva ownership del runtime y sesiones; M3–6 sigue solo en el candidato.
- **Gate UTC LIVE afinado por M2 en candidato:** dos muestras crecientes de UTC local prueban el horario de captura; barras MT5 requieren API/procedencia UTC, no tick del bróker. Ticks quedan diagnósticos y no desplazan rates. Pruebas focales de certificación/bar semantics: 35; suite completa combinada: 346 pass, una advertencia Pandas4. Runtime/tareas intactos.

## 2026-12-11 13:32 Ecuador — Gate LIVE compatible con timestamps MT5 UTC

- **Worktree:** candidato aislado `codex/ict3-06-07-20261211`; solo se ajustó el contrato de certificación UTC solicitado por M3–M6. Runtime M2, tareas, cuenta, bróker, calendario y destino remoto permanecen fuera de este cambio.
- **Solución:** el API Python MetaTrader5 `copy_rates_from_pos` aporta timestamps UTC sin aplicar `broker_clock_offset`. El gate LIVE ahora verifica dos muestras crecientes de reloj UTC local próximas a la captura y el contrato API/proveedor; ticks del servidor quedan como diagnóstico opcional. Renombró el check `broker_clock` a `capture_clock_utc` para expresar su fuente real.
- **Controles conservados:** ventana de captura LIVE, fecha/corte IANA, M15 finalizada exactamente al corte, frescura de todos los marcos, procedencia y hashes por proveedor, cobertura completa, observe-only, validación estructural, promoción y lectura remota. El offset de barras debe seguir en cero. Diagnósticos o fixtures no obtienen crédito live.
- **Cambios:** `tools/london/session_certification.py`, `tools/london/run_daily.py`, `tools/london/tests/test_session_certification.py`.
- **Verificación:** suite aislada `test_session_certification.py` + `test_bar_semantics.py`: 35 passed; `git diff --check` limpio. Incluye caso LIVE UTC elegible sin ticks y regresión de reloj local obsoleto. No hubo conexión a MT5, captura, publicación, ni despliegue.
- **Estado:** solución implementada en candidato y verificada en software; no operativa ni publicada. M2 conserva 0/10 hasta sesiones programadas completas con manifest/hash remoto y lectura positiva.
- **Siguiente paso:** lead M3–M6 ejecutará la regresión completa del candidato; después se requiere revisión/CI y ventana segura coordinada para cualquier promoción autorizada.
- Integración única M2–M3/6 del fix horario Dukascopy `c029d42`: hash de `dukascopy_session.py` verificado; 43 pruebas focales y suite completa combinada 349 pass, 1 warning Pandas4. Runtime/tareas intactos.
- Último preflight M2 reportado en lectura: cuatro tareas Ready/Enabled sin captura activa; latest remoto sin cambio; health 8766 no tiene listener y `/api/health` rechaza conexión. Se mantiene despliegue detenido; no se inició servidor. El fix Dukas del candidato conserva SHA d9f91facc58797d5db688695f0ccd2d8b7382c03b5f7c6dfc37acdd1f2cf853f.
- Health M2 (según reporte read-only): `CIRCUIT_OPEN`, worker null, `HEALTH_IDENTITY_MISMATCH`, recovery fallida y `MT5ConnectionError`/MT5 desconectado. No reiniciar ni reconectar; 8766 sigue abajo y deployment detenido. Logs fuera de rutas del checkout; pendiente path para verificación independiente.
- Verificación directa de status.json/supervisor.log: `CIRCUIT_OPEN`, worker null, observe-only, entry false, `MT5ConnectionError`, MT5 disconnected y 3 recovery failures. `worker_health_failed` aparece a 2026-12-11 08:57Z = 03:57 Ecuador (UTC−5). No restart/reconnect.
- M2 reporta preflight MT5 read-only posterior: terminal existente conectado a MetaQuotes-Demo, ticks 31/31 rutas MT5 con alias resuelto; sin login/saldo/OHLC, misma cuenta, shutdown al cerrar. Health supervisor sigue CIRCUIT_OPEN/worker null; deploy sigue detenido.
- M2 14:10 Ecuador reporta import preflight usando Python/CWD exactos de tareas: load_engine + ict.engine cargaron cinco módulos del pin real f453bf2 y D1/H4/H1/M15, sin MT5.initialize ni captura. No live credit; supervisor sigue CIRCUIT_OPEN, runtime/tareas quietos.

## 2026-12-14 08:20 Ecuador — revisiones especializadas M3–M6

- **Estado:** PARTIAL / SOFTWARE_VERIFIED; objetivo completo abierto. Sin escritura a runtime/tareas/producción, cuenta o bróker; sin capturas/publicaciones ni órdenes.
- **Modelos:** agentes GPT-6 Luna, medio, para M3, M4/B4 y M5; el coordinador verificó M6. Alcances separados.
- **M3:** 34 pruebas focales pass (test_ohlc_capture_render.py, test_bar_semantics.py, test_no_lookahead.py). El código confirma D1/H4/H1/M15, captura/export compartidos, velas cerradas y renderer de cuatro charts. Falta captura autorizada para certificar feed, UTC, calendario y concordancia real.
- **M4:** 0/1.032 segmentos B4 aceptados. Archivo principal PARTIAL; replay UTC y calendario sin verificar. Una copia local del exporter coincide con hash declarado, pero no tiene historial Git ni recibo que la vincule con los CSV; gaps D1/H4 requieren calendario MetaQuotes-Demo versionado. No se repitió búsqueda de acquisition log ni se descargó historia.
- **M5:** fixture sintético 4/4 pass; causalidad y marcos D1/H4/H1/M15 comprobados. No es evidencia de mercado, replay estratégico certificado ni live; se excluye adaptador legado M5/M1.
- **M6:** 18 pruebas focales pass; chequeos Node PASS. Simulación confirma aviso único, dedupe persistente y fuente anterior etiquetada histórica durante warm-up; no prueba cambio real de proveedor.
- **Candidato:** codex/ict3-06-07-20261211, HEAD df5e72d2755c46173f99e2d99aeb5c26c2ea29b9; pruebas sin cambios de código. Siguientes gates: recibo exporter→CSV/hash y calendario versionado; M2 live y lectura remota; captura autorizada motor→sidecars→manifest→4 charts y health/worker/revisión/feed/rollback antes de release.
- **Actualización del plan:** en este candidato aislado ICT-06 y ICT-07 pasan de PENDING/BLOCKED a PARTIAL para reflejar implementación y pruebas offline; la aceptación operacional queda explícitamente pendiente de captura OHLC real certificada y charts 4/4 cotejados con esa captura. No se modificó el plan de producción/base.
## Regresión completa repetida — 14 de diciembre de 2026

Se ejecutó la suite completa del candidato con el Python del proyecto: pytest -q -p no:cacheprovider → **349 passed, 1 warning** Pandas4 del pin. El pin ICT2 fijado f453bf2a9d35997cec774048a7ead25237399ac9 se verificó y enlazó temporalmente al mismo checkout que usa la prueba de integración; luego se quitó el junction, preservando intacto el pin compartido. Una primera repetición con junction a otro checkout de igual commit falló cerrada por comparar rutas de origen exactas (10 errores/1 fallo); repetir con la ruta exacta usada por el contrato dio 349/349. Esto fue diferencia del montaje de prueba, no cambio de código; se registra para reproducibilidad. Sin MT5, captura, publicación, runtime/tareas ni órdenes.