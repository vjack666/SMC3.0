# Bitácora IA — SMC 3.0

Registrar cada cierre documental o técnico con estado, evidencia, límites y
siguiente paso. Fechas y horas en America/Guayaquil.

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

## 2026-12-08 2026-12-08 15:09:46 -05:00 — Auditoría y prueba de snapshots Londres

- **Objetivo:** comprobar integridad del snapshot de Londres y su envío
  programado, usando exclusivamente el perfil demo MetaQuotes acordado.
- **Estado:** PARTIAL. Captura completa a nivel de bundle y validada localmente;
  no se publicó fuera de la hora programada. La siguiente transferencia aún
  requiere observar la tarea del 2026-12-09.
- **Corrección de configuración:** el diario local se alineó con el perfil
  privado MetaQuotes-Demo ya aprobado. El terminal activo coincidió con ese
  perfil y el modo fue DEMO. FundedNext queda fuera del uso activo del proyecto;
  no se registró ningún identificador de cuenta.
- **Catálogo:** GER40→DE40, NAS100→USTEC y SPX→US500 se verificaron con símbolo
  e historial MT5. UKOUSD y USOUSD no existen en el feed MetaQuotes Demo; se
  mantienen explícitamente no disponibles, sin sustitutos de otra clase.
- **Captura local:** run_daily.py para el corte 2026-12-08 con --no-publish
  produjo snapshot_id london0815_20261208_1796717700_a379887949. Validación
  9/9 PASS; 33 solicitados, 31 exportados, 0 obsoletos, 2 no disponibles;
  manifest 190/190 archivos y hashes correctos; 37/37 invariantes PASS.
- **Entrega:** esta prueba no hizo push ni cambió latest.json, que conserva
  2026-12-02. La lectura remota de la última publicación pasó con 203/203
  archivos. No se probó un push nuevo.
- **Base del publicador:** la rama local main se alineó con main remoto
  (25ec6a3). El commit local del intento incompleto quedó preservado en una
  rama de respaldo local, no publicada. No hay archivos staged; la siguiente
  tarea solo debe añadir su directorio de snapshot.
- **Horario:** ambas tareas Windows estaban deshabilitadas al inicio. Se
  habilitaron tras confirmar el perfil demo y la validación local. Próximas
  horas de tarea: 2026-12-09 02:20 BST-check y 03:20 GMT, America/Guayaquil.
- **Cambios rastreados:** aliases del catálogo en index.html, prueba offline
  de esos aliases y esta documentación. La configuración con identidad MT5
  permanece privada e ignorada por Git.
- **Grafo y memoria:** Graphify update . terminó con código 0 y generó el grafo
  local de código (899 nodos, 2.178 aristas, 54 comunidades). El segundo update
  no cambió la topología; la extracción semántica de Markdown requiere
  /graphify --update, que no está disponible en esta sesión. Handoff Engram:
  msg_XBkzsNx-uCTaRMjXhmQW9.
- **Siguiente paso:** dejar Windows iniciado, sesión abierta y MT5 en el perfil
  demo aprobado; después comprobar londres_run.log, push, remote_verify y
  latest.json tras la ventana programada.

## 2026-12-08 15:30 -05:00 — Auditoría de tareas duplicadas y fallo programado

- **Objetivo:** conservar las tareas Londres originales, eliminar disparos
  redundantes y comprobar si el envío automático quedó operativo.
- **Estado:** PARTIAL. Se corrigió la duplicación local; no hay evidencia de un
  envío nuevo remoto y no se declara confirmado el ciclo automático completo.
- **Agentes de auditoría:** tres revisiones en paralelo. La fuente del proyecto
  identifica `_BST` y `_GMT` como tareas canónicas; ambas usan el mismo runner.
  El tercer resultado halló el monitor Codex de las 09:00, que solo revisa GitHub
  y avisa; no genera ni publica snapshots.
- **Cambio de tareas:** no se crearon tareas. Se deshabilitó la tarea compuesta
  `ICT3_Londres_0815` porque repetía los disparadores 02:20 y 03:20 y la misma
  acción. Se verificaron `_BST` y `_GMT` habilitadas y `ICT3_Londres_0830`
  intacta. El monitor Codex y las tareas separadas 08:30 no se modificaron.
- **Precondiciones actuales (15:38 GYE):** servicio Schedule en ejecución; las
  tareas canónicas son interactivas y esperan el 2026-12-09 02:20/03:20. La
  conexión MT5 se verificó contra el diario: servidor MetaQuotes-Demo y modo
  DEMO, sin guardar ni mostrar el número de cuenta. La sesión de Windows y MT5
  deben permanecer disponibles; la tarea no está configurada para recuperar
  una ejecución perdida cuando el equipo estuvo apagado.
- **Historial:** el canal `Microsoft-Windows-TaskScheduler/Operational` está
  deshabilitado. `Get-ScheduledTaskInfo` muestra que la compuesta corrió el
  08-dic 03:20 y terminó con código 1; las tareas canónicas tenían como último
  resultado el fallo `2147946720` del 06-dic. No hay eventos detallados.
- **Prueba automática del 08-dic:** el disparo 02:20 terminó `TOO_EARLY` según
  el control de zona GMT, como corresponde al disparador estacional inactivo.
  El disparo 03:20 pasó frescura pero registró `export FAIL`, 4 archivos y
  `validación del bundle fallida; no se publica`.
- **Prueba local posterior:** el bundle regenerado a las 14:59 GYE pasó 9/9
  checks, 190/190 entradas del manifest, offset de broker 7200 s y 37/37
  invariantes; 33 símbolos solicitados, 31 exportados y 2 no disponibles. Fue
  `--no-publish`. `latest.json` sigue apuntando al 02-dic, con la última
  verificación conocida de 203/203 archivos; el push nuevo no se probó.
- **Limitación y siguiente paso:** observar el siguiente disparo GMT
  (2026-12-09 03:20 GYE), confirmar `export PASS`, commit/push, lectura remota y
  `latest.json` actualizado. No reemplazar el par original ni ejecutar un push
  manual fuera del horario acordado.
- **Memoria y grafo:** se actualizaron `docs/AI_MEMORY_GRAPH.md` y este registro.
  `graphify update .` terminó con código 0: 900 nodos, 2.179 aristas y 63
  comunidades. La extracción semántica Markdown requiere `/graphify --update`
  y no está disponible en esta sesión; conservar esa limitación explícita.
  Guardar el handoff final en Engram.

## 2026-12-09 08:16 -05:00 — Resultado RBNZ y cruces NZD en Londres

- **Objetivo:** contrastar el OCR del RBNZ del 9-dic-2026 con el snapshot ICT 3.0
  publicado, solo con datos MT5 del servidor y D1/H4/H1/M15. No se autorizaron
  ni ejecutaron operaciones.
- **Resultado macro:** RBNZ elevó el OCR 25 pb a 3,00%; indicó que más alzas
  probablemente serán necesarias, sujetas a la evolución de la inflación a
  medio plazo. La inflación alta asociada a energía convive con salarios,
  expectativas y demanda doméstica más contenidos. Fuente: [comunicado RBNZ]
  (https://www.rbnz.govt.nz/news-and-events/news/2026/12/ocr-increased-by-25-basis-points-to-3-percent).
- **Snapshot consultado:**
  `reports/ict3_london/snapshots/2026-12-09/london_0815/`, corte real 08:15 UTC,
  offset MT5 +7200 s. Incluye EURNZD, GBPNZD, NZDCAD, NZDCHF, NZDJPY y NZDUSD;
  no incluye AUDNZD. Los sesgos de cinco de seis favorecen NZD según la moneda
  base/cotizada; todos permanecen `WAIT_CONTEXT`. NZDUSD conserva estructura
  alcista en D1/H4/H1/M15, pero `long_in_premium`; evento del PDH a la hora del
  comunicado aceptado y retestado, con FVG M15 0.54192–0.54302 invalidado a las
  06:45 UTC por cierre contra su límite estructural. NZDCAD y GBPNZD también
  terminan sus POI del día en `POI_INVALID`; NZDJPY carece de POI causal y
  NZDCHF sigue en retesteo. Los estados son mecánicos y no prueban causalidad.
- **Datos y límites:** las seis parejas tienen última barra cerrada sin lag en
  D1/H4/H1/M15, pero frescura `PARTIAL_FEED` en esos marcos; NZDJPY M15 registra
  579 barras ausentes. Los informes dicen que no conservan OHLC completos.
  `events.json` muestra `asof_utc` 10:15 y `asof_real_utc` 08:15; aplicar el
  offset de 7200 s antes de alinear horas con el anuncio. No puede calcularse
  retorno/evento ni establecerse causa desde este bundle.
- **Fuentes:** publicación ICT3 en GitHub, reportes y JSON del corte anterior;
  comunicado oficial RBNZ enlazado arriba. No se usaron precios técnicos de
  otras fuentes ni feed MT5 en vivo.
- **Estado:** análisis completado con limitación causal. Para medir reacción y
  persistencia hacen falta velas MT5 publicadas con OHLC completo, antes y
  después de ambos horarios, en D1/H4/H1/M15, además de un corte posterior a
  08:15 UTC. Siguiente paso: reconciliar la cronología con esos datos si se
  publican; no inferir causalidad por coincidencia temporal.
- **Cierre de memoria/grafo:** handoff guardado en Engram `conv_i47hxbEeTVHLwRRAiIOSK`.
  `.venv/Scripts/graphify.exe update .` terminó con código 0 y actualizó el
  grafo de código (902 nodos, 2.181 aristas, 63 comunidades). La extracción
  semántica Markdown requiere `/graphify --update`, no disponible aquí; no se
  declara refrescada.

## 2026-12-09 09:35 -05:00 — Archivo histórico MT5 y replay Londres

- **Objetivo:** completar datos ausentes recientes y reunir dos años D1/H4/H1/M15
  para el catálogo ICT3 de 33 instrumentos; dejar trazabilidad para el análisis
  posterior de invalidaciones. No se autorizaron ni ejecutaron operaciones.
- **Estado:** `PARTIAL`. La descarga de barras terminó, pero no existen capturas
  ICT3 originales de dos años y el histórico MT5 de cuatro índices tiene huecos
  de 48–55 días sin sustituto idéntico verificado.
- **Cambios:** se añadió `tools/london/archive_two_years.py`. El archivo está en
  `datasets/ict3_history_2y_2024-12-09_2026-12-09/`, particionado por año/mes y
  proveedor. Reúne 132 series y 3.284 CSV mensuales: 31 símbolos de
  MetaQuotes-Demo y Brent/WTI de Dukascopy en carpetas separadas. Total
  2.143.909 filas y 194.420.536 bytes. La marca MT5 se conserva como reloj
  bruto del bróker; solo se registró +7200 s en el snapshot del 09-dic y no se
  extrapola a años anteriores. Dukascopy conserva bid/UTC y no se usa como feed
  MT5.
- **Integridad:** hash y conteo de filas verificados en los 3.284 archivos, cero
  discrepancias; cero duplicados y cero velas OHLC inválidas. `download_status`
  es `COMPLETE`; `data_quality_status` es `REVIEW_REQUIRED` y el archivo queda
  `PARTIAL` por huecos largos.
- **Huecos MT5 (fechas en reloj del bróker):** DE40, 23-jul a 09-sep-2025
  (~48,6 días); US30, US500 y USTEC, 16-jul a 09-sep-2025 (~55,2 días) en
  D1/H4/H1/M15. Se revisaron US30M,
  US500M y USTECH100M; las diferencias de tick, contrato y cierres impiden
  fusionarlos como alias exactos. Los seis cruces NZD tienen las cuatro
  temporalidades en MT5, cero duplicados/OHLC inválido y sin huecos mayores a
  siete días (máximo M15 ~49,2 h, compatible con cierre semanal).
- **Símbolos no disponibles:** el terminal no ofrece Brent/WTI CFD bajo alias
  MT5 válidos. `WTI` y `USO` del catálogo son equity/ETF. Se guardó Dukascopy
  como fuente sustituta, sin integrarlo a ICT3 ni presentarlo como precio MT5.
- **Snapshot faltante:** replay del 07-dic-2026 en
  `reports/ict3_london/reconstructed/2026/12/07/london_0815/`, corte 08:15 UTC,
  offset +7200 tomado del snapshot del 09-dic, validación PASS, 31 símbolos
  exportados y 2 no disponibles. 29 `WAIT_CONTEXT`, 2 `OBSERVABLE_SETUP`,
  ninguno con `entry_authorized=true`. `RECONSTRUCTION_NOTICE.json` advierte
  que los datos son un replay de barras actuales, no una captura original.
  `latest.json` no se cambió; no hubo publicación.
- **Límites:** una captura compacta diaria pesa ~15 MB, por lo que reconstruir
  dos años completos generaría miles de archivos y varios GB. Las barras brutas
  están archivadas para análisis; los offsets históricos y los huecos de
  índices deben resolverse antes de afirmar que el backfill ICT3 es fiel.
- **Siguiente paso:** estudiar por qué ICT3 invalida POI con frecuencia en los
  cruces NZD usando exclusivamente barras MT5 y D1/H4/H1/M15; separar los
  invalidadores mecánicos de un posible exceso de invalidación y conservar el
  estado de observación sin autorizar entradas.
- **Memoria/grafo:** Engram handoff `conv_qGIntsyPb4GAAeMKpXyAp`; se actualizó
  `docs/AI_MEMORY_GRAPH.md`. `.venv/Scripts/graphify.exe update .` terminó con
  código 0 después de los cambios, actualizando el grafo de código. La extracción
  semántica de Markdown requiere `/graphify --update` y no está disponible en
  esta sesión; no se declara regenerada.

## 2026-12-09 09:42 -05:00 - Certificación del laboratorio ICT 3.0, Fase 0

- **Objetivo:** auditar entorno, ramas, identidad/arquitectura ICT2/ICT3, datos, línea base y preparación de integración desde este chat.
- **Estado:** PARTIAL. No hay un entorno Codex Cloud ejecutable en esta sesión (`list_cloud_environments` devolvió MCP -32000); los resultados ejecutables son de Windows aislado y no certifican la nube.
- **Checkout:** GitHub confirma `main` remoto `5b2a882f4e0e220c34b5f4bbbc915f83443979dd`; la línea base limpia disponible es `28d16fdadca5ad363ef2070cb3b24c319982c49c`. El commit remoto agrega 40 archivos Markdown y no cambia código/pruebas. No se hizo fetch, push, merge ni se invocó GitHub Actions. La CLI remota fue bloqueada por proxy; las lecturas usaron el conector GitHub.
- **Entorno:** Windows NT 10.0.26200.0, 8 procesadores lógicos, PowerShell 7.7.0, Git 2.56.1, Python 3.12.16, Node 26.13.1 y 64.6 GB libres. `pip check` pasó; MetaTrader5 5.0.6231, pandas 3.1.1, pytest 8.3.5 y tzdata 2026.6 importaron. No se instalaron paquetes.
- **Pruebas aisladas:** `node --check app.js`, `python -m compileall -q -f .` y diez importaciones pasaron. Pytest: 211 PASS de 222 descubiertas (183 raíz, 28 Londres); tres pruebas raíz se excluyeron y Londres tuvo 6 FAIL + 2 ERROR por bloqueos a `TemporaryDirectory`/`tmp_path`. Fallos: `test_two_writes_produce_identical_bytes_and_hashes`, `test_second_write_reports_no_changes_and_no_duplicate_files`, `test_content_change_changes_bundle_hash`, `test_manifest_hash_matches_lf_normalized_bytes`, `test_crlf_file_verifies_after_lf_normalization`, `test_corrupted_checksum_is_detected`; errores: `test_publisher_refuses_unrelated_preexisting_staging` y `test_publisher_refuses_unrelated_local_commits`. Unittest compatible pasó 183/186 y OOS/interfaz 33/33. La suite integral se interrumpió en el caso 162; se reprodujeron `PermissionError` y `WinError 5`, incluso con TEMP/TMP dentro de la raíz aislada escribible.
- **Motor:** el repo ICT2 independiente está fijado en `f453bf2a9d35997cec774048a7ead25237399ac9`, limpio y con `fsck` correcto; el cargador resolvió cinco funciones del motor real. El flujo ICT3 usa D1/H4/H1/M15, velas cerradas y `OBSERVE_ONLY_NO_ORDER`/`entry_authorized=false`. `ict3_oos.py` aún permite M1/M5 en generación sintética, inventario y prefijos; el descubrimiento usa catálogo estático y el validador integral no se invoca al construir cada respuesta de producción.
- **Datos:** Paquete publicado 50c7d138de7acef7c162a36b755af7ae08a34b57: 8 CSV, 131.965 filas, dos símbolos; hashes/tamaños concordantes al reconstruir CRLF. 131.957 aperturas son nominalmente cerradas, pero faltan UTC histórico y atribución independiente. Archivo local: 3.084 CSV MT5 (1.996.527 filas, 149.271.993 bytes, 31 instrumentos/124 series) más 200 CSV Dukascopy (147.382 filas, 10.950.405 bytes), separados del feed MT5. Los 3.284 CSV (2.143.909 filas; 160.222.398 bytes) concuerdan con sus manifiestos. La carpeta suma 4.798 archivos/194.427.787 bytes, incluidos caches/manifest/README; el total previo 194.420.536 no se reproduce. MT5 queda PARTIAL/REVIEW_REQUIRED por 17.646 huecos y reloj/procedencia sin resolver; UKOUSD y USOUSD no están disponibles en MT5. El replay histórico lee M5/M1 en RETESTING_POI y admite apertura igual al corte, por lo que no acredita replay M15-only.
- **Ramas/PR:** 12 ramas remotas y tag `reproducible-ict3-mt5-20261204` auditados. PR #1/#2 fusionados; PR #3 abierto, 2 commits/20 archivos, `mergeable=false`. Londres `latest.json` apunta al 09-dic con PASS técnico para 31/33, mientras PR #3 exige cobertura completa; resolver el contrato antes de promover. NY `latest.json` apunta al 01-dic. Recuperaciones selectivas: supervisor `c70e65b`; certificado de PR #3 tras reconciliar promoción; radar/FVG/NY de `aef478c`; solo parche OOS acotado de `f131248`; preservar `50c7d13` como paquete histórico sin ejecutar su replay.
- **Siguiente paso:** habilitar un entorno Codex Cloud y repetir la línea base en remoto `5b2a882`; certificar reloj/procedencia y resolución 31/33; cerrar M15-only OOS. Después, la siguiente fase completa es G1 ICT-01/02 (supervisor/ciclo de vida y catálogo dinámico), antes de G2 (certificación/sesiones y NY). No se verificó operación en vivo ni se enviaron órdenes.
- **Archivos/residuo:** no se modificó código de producto. Esta bitácora y `docs/AI_MEMORY_GRAPH.md` son los archivos fuente actualizados. La copia y los registros de pruebas siguen en `C:\Users\v_jac\AppData\Local\Temp\ict3-phase0-baseline-a681b81abb264497823402a28f3c4041`; la revisión automática rechazó el borrado recursivo (`blocked by policy`), no se intentó otra vía.
- **Grafo/handoff:** grafo fuente actualizado; handoff Engram conv_eU2NUMKjD9VqCBBUncOaC; Graphify local actualizado a 906 nodos, 2.185 aristas y 61 comunidades. `/graphify --update` no está disponible para extraer semántica Markdown.

## Módulo 1 — infraestructura local — 2026-12-09

- **Estado:** `PARTIAL / BLOCKED` en operación. Se integró en el checkout local el supervisor recuperado de `c70e65b` y las correcciones de DEMO/salud; la rama de trabajo contiene `6642845` y `0ddf86a`. La rama `codex/rollback-module1-20261209` conserva el `main` local `28d16fd` como referencia de reversión. No se hizo push ni se ejecutaron acciones remotas.
- **Seguridad:** `diario.verify_account` ahora exige login/servidor configurados y `trade_mode=DEMO`; se verificó la cuenta configurada sin mostrar identificadores. `/api/health` requiere `HEALTHY`, motor `LIVE`, conexión MT5 y `entry_authorized=false`. No se enviaron órdenes.
- **Dependencias:** Python 3.12.16; MetaTrader5 5.0.6231; pandas 3.1.1; pytest 8.3.5; ICT2 fijado en `f453bf2a9d35997cec774048a7ead25237399ac9`.
- **Pruebas:** suite focal servidor/demo: 47 PASS, 2 SKIP. Batería focal amplia: 55 PASS, 7 SKIP, 2 FAIL por `WinError 5` al crear/escribir/limpiar temporales de procesos Windows. `git diff --check` y compilación Python pasaron. La suite completa no concluyó: pytest encontró directorios temporales preexistentes inaccesibles; al excluirlos, una prueba de catálogo esperaba `GER30` no presente en el catálogo MT5 vigente y el guardado de prueba volvió a bloquearse en `NamedTemporaryFile`.
- **Acceso directo:** se comprobó que el `.lnk` existente apunta al `pythonw.exe` del proyecto y a `tools/ict3_open_app.py`; ambos existen. La aplicación aún no llegó a abrirse.
- **Bloqueo de operación:** `127.0.0.1:8766` sigue cerrado. `_do('START')` falla al abrir `data/server-lifecycle/supervisor.log` (`PermissionError 13`). Las ACL observadas ya conceden control total a usuario/SYSTEM/administradores y el verificador ACL del proyecto las acepta; un sondeo de escritura desde la sesión también fue rechazado en `%LOCALAPPDATA%`. No se cambiaron ACL ni controles de seguridad. La consulta de tareas Windows y la interfaz del Programador fueron denegadas por la sesión, por lo que duplicados, triggers instalados y reapertura no están verificados. El código registra viernes 15:00 y lunes 00:00 America/Guayaquil, pero eso no prueba que estén instalados.
- **Siguiente:** continuar el Módulo 2 en trabajo aislado mientras la verificación operativa permanezca bloqueada. Retomar el arranque de Módulo 1 cuando la sesión permita escrituras de runtime y lectura del Programador de tareas.
- **Memoria/grafo:** este registro debe sincronizarse con Engram y Graphify. La arquitectura cerrada es MT5 para 31 instrumentos y Dukascopy para Brent/WTI; no reabrir selección de proveedor ni descargar el histórico de dos años.
- **Cierre Engram/Graphify:** handoff Engram `conv_BpOya_Z9lXY0Bo_6Ropxh`; `.venv\Scripts\graphify.exe update .` terminó con código 0 y dejó 1.122 nodos, 2.833 aristas y 56 comunidades. El índice de código sí se actualizó; la extracción semántica de Markdown no está disponible en esta sesión.

### Actualización Módulo 1 - runtime y prueba de arranque - 2026-12-09

- **Rama/commit:** `codex/module1-server-lifecycle-20261209`, commit local `a0a5cdc` (sobre `6642845` y `0ddf86a`). El cambio de ruta se aplicó también al checkout principal; no hubo push. El runtime nuevo usa `runtime/ict3-server-lifecycle`, preserva `data/server-lifecycle` y admite leer la clave/estado heredados. La clave anterior se valida y reutiliza sin copiarla ni reescribir sus ACL.
- **Pruebas repetidas en la rama aislada y en el checkout:** `pytest -p no:cacheprovider --basetemp=runtime/ict3-server-lifecycle/_test-tmp test_server_lifecycle.py test_supervisor_entry.py test_diario_demo_guard.py test_server_health.py test_ict3_weekend_windows_integration.py`: 50 PASS, 5 SKIP en cada ejecución. `py_compile` de supervisor/lanzador/pruebas y `git diff --check`: PASS.
- **Arranque real:** `127.0.0.1:8766` permanece cerrado. El lanzamiento se detuvo antes de crear supervisor/worker porque Windows denegó `icacls.exe /inheritance:r /grant:r` sobre la carpeta runtime nueva. Su ACL heredada contiene dos SID no resueltos con permiso `Modify`; la creación de una carpeta con ACL estricta también dejó el acceso de escritura bloqueado por esta sesión. No se cambiaron permisos ni se guardó una clave bajo esa ACL. No hubo órdenes.
- **Acceso directo/tareas:** el destino del `.lnk` sigue verificado estáticamente, pero no se pudo completar la apertura de la aplicación. La lectura del Programador de tareas sigue denegada; duplicados y horario efectivo quedan sin verificar.
- **Estado final:** `PARTIAL/BLOCKED` operacional. Para certificar el proceso real se requiere que la sesión permita crear el directorio privado con ACL verificable y consultar el Programador. La rama guarda el código; el rollback local conserva `28d16fd`.
- **Grafo:** tras los cambios, `.venv\Scripts\graphify.exe update .` reindexó el código: 1.132 nodos, 2.867 aristas y 66 comunidades. No se regeneró la extracción semántica Markdown.

## 2026-12-09 12:45 -05:00 - Revisión contratos/MD + reporte GPT publicado (cierre parcial)

- **Objetivo:** leer contratos/MD del proyecto y ejecutar resolución técnica del reporte GPT sin reiniciar Fase 0 ni publicar código de producto incompleto.
- **Contratos/MD leídos completos:** `AGENTS.md` (raíz y `SMC3.0/`), `README.md`, `docs/CONTRATO_MEMORIA_IA.md`, `docs/AI_MEMORY_GRAPH.md`, `docs/specs/ict3_master/*` (6), `docs/ict3/*.md` (33) y `docs/research/*.md` (2). Inventario total de `.md` revisado por listado; no se leyó cuerpo de snapshots/reportes generados (`reports/**`).
- **Permisos/entorno:** `eva\v_jac`, `Medium Mandatory Level`. ACL repo/runtime con FullControl para usuario/SYSTEM/Administradores; probe crear/escribir/renombrar/borrar en `runtime/ict3-server-lifecycle/_permprobe` = OK. `TEMP/TMP` = `C:\Users\v_jac\AppData\Local\Temp`. Fallo ACL histórico no reproducido en esta sesión. No se modificaron UAC/Defender/AppLocker/políticas. OpenCode CLI no estaba en PATH; config usuario detectada en `%USERPROFILE%\.config\opencode\opencode.json`.
- **NY ruta corregida:** remoto canónico `reports/ict3_newyork/latest.json` existe (2026-12-01, `VALIDATED/PASS`, 202 archivos, `OBSERVE_ONLY_NO_ORDER`). `reports/ict3_ny/latest.json` es ruta incorrecta (404) y no debe usarse. Bloqueo real M2: puntero NY vigente no promovido/certificado.
- **Evidencia local:** `.venv\Scripts\python.exe -m pytest -q -rs` => 283 PASS, 7 SKIP, 1 warning (Pandas4Warning ICT2). `python -m unittest discover -v` => 201 OK, 2 SKIP. `node --check app.js` OK. `compileall` OK. Skips M1 explicados (desktop interactivo / IPC Windows / named-pipe live / child aislado).
- **Supervisor observado (sin reinicio):** `server_lifecycle status/health` => `SUPERVISOR_OFFLINE` / `STALE_RECORD`, puerto 8766 cerrado, `http_health=null`, error canal `[WinError 2]`; registro stale previo 2026-12-09T17:23:03Z con `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`.
- **Cambio local no publicado:** `test_market_notices.py` ajustado a símbolos MT5 válidos `DE40/US500` (alineación de contrato; no debilita aserción).
- **Publicación:** no se publicó código de producto. Reporte saneado `docs/ict3/REPORTE_BLOQUEOS_PARA_GPT_20261209.md` publicado en rama dedicada `report/gpt-blockers-20261209` (commit `1f8b6a0`, base `origin/main 5b2a882`) sin PR a `main`. Workflow `ict3-validation.yml` dispara solo en push/PR a `main` + `workflow_dispatch`.
- **Cierre memoria/grafo:** Engram `mem_save` id 1 (`ict3/cierre/20261209-contratos-reporte-gpt`, project `smc3.0`). Graphify código actualizado: 1132 nodos, 2865 aristas, 67 comunidades (`graphify.exe update .`). Extracción semántica Markdown no regenerada en esta sesión.
- **Estado:** `PARTIAL/BLOCKED`. M1-M6 no certificados al 100%; faltan cert operativa M1, pipeline NY/London M2, integración M3, certificación M4, replay/OOS M5, release M6. Siguiente elegible: M1 (evidencia operativa controlada) + M2 (reparación/certificación pipeline NY ruta canónica) en paralelo seguro.
