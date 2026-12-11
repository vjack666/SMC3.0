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
## Módulo 1 — actualización de certificación aislada — 2026-12-09 18:54 -05:00

- **Estado:** `PARTIAL`. Se preservó el checkout principal con cambios locales y no se repitió Fase 0. Trabajo y pruebas ejecutadas desde `SMC3.0.worktrees/module1-server-20261209`, branch `codex/module1-server-lifecycle-20261209`, HEAD `3f3655286ca493f762bfac86d6f8ca39f2b55d01`; se preservaron los dos parches no rastreados preexistentes.
- **Operación (evidencia diferenciada):** Dot informó el 2026-12-09 18:17 Ecuador que `127.0.0.1:8766` respondía `HEALTHY`, motor `LIVE`, frontend listo, MT5 `CONNECTED`, catálogo 33, `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`. Comprobación directa posterior de solo lectura confirmó health, `weekly_state=NORMAL` y las guardas. `icacls runtime/ict3-server-lifecycle` mostró permisos explícitos a Administradores, SYSTEM y `EVA\v_jac`. La atribución de salud de las 18:17 se conserva como observación de Dot.
- **Tareas:** `Get-ScheduledTask` encontró diez entradas ICT3/8766. Dos habilitadas (`ICT3_Server_Supervisor`, `ICT3_Weekend_Reconcile`) y ocho deshabilitadas. El reconciliador muestra triggers semanales viernes 15:00 y lunes 00:00 -05:00, más disparadores de sesión/reanudación. No se operaron tareas ni se observó un ciclo real. Acciones apuntan al checkout principal.
- **Verificación aislada:** con el Python fijado del checkout y cwd en el worktree, `pytest -q test_server_lifecycle.py test_desktop_launcher.py test_supervisor_entry.py` → 48 passed, 4 skipped; `pytest -q test_desktop_launcher.py` → 8 passed, 2 skipped; rollback dirigido → 1 passed; IPC Windows, worker administrado en puerto efímero, SDDL e identidad de proceso con `ICT3_LIFECYCLE_LIVE_IPC=1` → 4 passed. `git diff --check` pasó. Los skips de GUI/IPC se explican por plataforma/opt-in; la corrida opt-in se aisló en fixture temporal. No se usó 8766 ni se reinició Eva.
- **Pendiente:** comportamiento de maximizar/reutilizar ventana nativa y ausencia de consola residual no se observó en GUI; recuperación y rollback de una instancia real no se ejecutaron; no hay ciclo viernes-lunes observado ni comprobación exhaustiva de duplicados bajo todos los nombres. No afirmar 100% ni `OPERATIONAL` completo.
- **Siguiente paso:** preparar un ciclo de aceptación en host o sesión aislada con configuración apuntando a runtime, pipe y puerto efímeros, y validar la enumeración de tareas/identidades contra el registro de tareas completo; luego solicitar únicamente la autorización operativa necesaria para observar recuperación/ciclo si no puede aislarse.
- **Continuación 2026-12-09:** `pytest -q test_desktop_launcher.py::DesktopLauncherTests::test_windows_reuses_restores_and_maximizes_isolated_panel` con `ICT3_TEST_GUI=1` → 1 PASS. El fixture abrió HTTP y ventana locales temporales, comprobó maximizar/restaurar/reutilizar y limpió ambos. `pytest -q test_desktop_launcher.py::DesktopLauncherTests::test_windows_shortcut_interpreter_has_no_console` → 1 PASS. El inventario de tareas volvió a contar 12 relacionadas en raíz (`2 Ready`, `10 Disabled`). Health directo volvió a mostrar `HEALTHY`, `LIVE`, frontend listo, MT5 conectado, 33, `weekly_state=NORMAL`, observe-only y `entry_authorized=false`. No se ejecutó el `.cmd` productivo, recuperación operativa ni ciclo semanal.
- **Recuperación integrada aislada — 2026-12-09:** se amplió únicamente `test_server_lifecycle.py` en el worktree `codex/module1-server-lifecycle-20261209`. El worker HTTP de fixture reporta `STALLED` mediante archivo bandera, el supervisor aplica período de gracia y `_recover_unhealthy_worker` detiene/inicia el proceso real de prueba en puerto efímero. Se verificó nueva identidad/PID, health `HEALTHY`, y después apagado semanal controlado. Test dirigido `ICT3_LIFECYCLE_LIVE_IPC=1 pytest -q test_server_lifecycle.py::test_windows_managed_child_starts_reuses_and_stops_on_ephemeral_port` PASS; regresión focal **48 passed, 4 skipped**, `git diff --check` PASS. No modifica producto ni toca MT5/8766. Esto corrige falta de cobertura integrada aislada; la causa histórica del timeout y recuperación en Eva continúan pendientes.
- **Operación controlada en Eva — 2026-12-10 00:23 UTC:** preflight confirmó DEMO, terminal conectado, 0 posiciones y 0 órdenes. `python server_lifecycle.py restart` controlado produjo backup runtime de 6 archivos con manifest SHA-256 `74cd218d…`, reinició el worker y devolvió `HEALTHY` en ~4,5 s. Luego se finalizó intencionalmente solo el worker supervisado PID `20884`; el supervisor continuó activo, registró `worker_crashed` exit `4294967295`, reinició PID `9892` con nueva instancia en ~3,1 s. Health/status posterior: `RUNNING`, `worker_ready=true`, revisión `c2269758…` coincidente, `HEALTHY`, motor `LIVE`, MT5 conectado, catálogo 33, `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`, `restart_count=1`; consulta MT5 posterior: Demo, 0 posiciones, 0 órdenes. Supervisor PID `20348`, MT5 y tareas no se tocaron. Rollback operativo y ciclo real semanal siguen pendientes.
- **Rollback de release en Eva — 2026-12-10 00:28–00:29 UTC:** backup exacto de `smc.py`; sonda temporal por marcador que solo afecta `smc.py serve --managed`; con sonda presente, suite exacta `RELOAD_TESTS` (server lifecycle/health, desktop launcher, weekend drain, market notices, motor) → 59 passed / 4 skipped. Sonda verificada con exit code 97 y sin lanzar worker. Preflight MT5 confirmó Demo, 0 posiciones, 0 órdenes. `server_lifecycle.py reload` guardó backup de 6 archivos (`manifest_sha256=443a80f0…`), paró worker controladamente, rechazó candidato tras health timeout, restauró release `sha256:c2269758…`, e inició PID `11436`/instancia nueva. Resultado CLI `rolled_back=true` (código 1 por candidato rechazado); log `candidate_rolled_back` confirma candidato `edac0211…` y release restaurado `c2269758…`. Estado final `RUNNING_ROLLED_BACK`, `worker_ready=true`, health `HEALTHY`, revisión coincidente, motor `LIVE`, MT5 `CONNECTED`, catálogo 33 y guardas intactas; 0 posiciones/órdenes. Marcador y backup de sonda retirados. Regresión posterior sin sonda: 59 passed / 4 skipped; `git diff --check` PASS. No se modificaron MT5, tareas ni envío de órdenes. Pendientes: launcher productivo sin consola residual y ciclo semanal programado real.
- **Launcher productivo:** solicitud de ejecución `abrir-smc.cmd` bloqueada por control de lanzamiento antes de crear procesos; no se alteró el estado. GUI temporal maximizar/reutilizar y `pythonw` sin consola siguen aprobados en las pruebas aisladas. El proceso residual específico del `.cmd` permanece `NOT_VERIFIED`.

## Módulo 1 — launcher y tareas — 2026-12-09 19:37 -05:00

- **Objetivo:** continuar la certificación del launcher y revalidar tareas Windows, sin repetir Fase 0 ni tocar la instancia activa más allá de la operación ya autorizada.
- **Launcher productivo:** se abrió `abrir-smc.cmd` mediante el Explorador de Windows. `sky.list_windows` observó una ventana Edge con título `SMC 3.0 · Mesa de análisis`. La health posterior en `http://127.0.0.1:8766/api/health` fue `HEALTHY`, `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`, motor `LIVE`, frontend listo, MT5 `CONNECTED`, catálogo 33; PID `18300` e `instance_id=28e308672ccf489b924f21a5cd357a50` coincidieron con la observación inmediatamente anterior al lanzamiento. Una consulta posterior de procesos (00:43 UTC), excluyendo el PID de PowerShell de auditoría `11884`, no halló proceso `pythonw.exe` con `ict3_open_app.py` ni `cmd.exe` con `abrir-smc.cmd`; esto acredita que no quedó vivo el proceso del launcher, pero no inspecciona por sí solo toda ventana de consola. La interfaz de escritorio detuvo la inspección al recibir Escape antes de una segunda apertura y de una lectura del estado visual de la ventana. Por tanto, idempotencia, maximización efectiva y ausencia visual de consola residual siguen `NOT_VERIFIED`.
- **Tareas Windows:** `Get-ScheduledTask` + `Get-ScheduledTaskInfo` sobre nombres/acciones con `ICT3`, `8766`, `SMC3.0` o `server_lifecycle` encontró 12 tareas: `ICT3_Server_Supervisor` e `ICT3_Weekend_Reconcile` están `Ready`, ambas apuntan al checkout principal y tienen acciones distintas; diez tareas históricas/de prueba están `Disabled`. No se encontró una duplicación habilitada de las acciones del Módulo 1. `ICT3_Weekend_Reconcile` reporta próximo disparo viernes 2026-12-11 15:00 -05:00; esto no acredita el cierre del viernes ni la reapertura del lunes.
- **Estado:** Módulo 1 permanece `PARTIAL`. Reinicio, recuperación del worker y rollback operativo ya están observados y documentados en la entrada anterior. Cero órdenes; guardas de observación vigentes. No se cambió el estado de tareas ni la configuración de MT5.
- **Siguiente comprobación:** repetir el launcher una segunda vez y verificar misma ventana maximizada y ausencia de consola solo si la interacción de escritorio puede continuar sin que el usuario vuelva a detenerla; luego esperar y observar el ciclo real del viernes 11-dic 15:00 al lunes 14-dic 00:00 Ecuador. No simular esos límites como ciclo real.

### Continuación — segunda apertura del launcher — 2026-12-09 19:51 -05:00

- **Prueba operacional:** se abrió `abrir-smc.cmd` por segunda vez desde el Explorador. `sky.list_windows` mostró exactamente una ventana `SMC 3.0 · Mesa de análisis`, conservando handle `87295816`; la inspección de accesibilidad mostró el botón `Restaurar`, evidencia de que estaba maximizada. El log privado del launcher registró `APP_OPENED` a `00:34:57Z` y `00:45:26Z`.
- **Sin consola residual:** tras la segunda apertura, `sky.list_windows` no encontró títulos de consola; `Get-Process` encontró 0 ventanas con título consola/launcher; y una consulta de `Win32_Process`, excluyendo el PID de auditoría `8728`, encontró 0 `pythonw.exe` con `ict3_open_app.py` y 0 `cmd.exe` con `abrir-smc.cmd`. La consulta de health a `00:51:06Z` mantuvo PID `18300`, instancia `28e308672ccf489b924f21a5cd357a50`, `HEALTHY`, `LIVE`, frontend listo, MT5 conectado, catálogo 33, `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`.
- **Límite de autenticación UI:** el panel mostró `Falta el token de acceso local`. El código `app.js` lee el token de fragmento o abre un prompt de entrada para los endpoints protegidos `/api/journal`, `/api/sync` y `/api/notes`; la interacción terminó por Escape y el prompt quedó sin token válido. No se leyó ni copió el token local, no se llamó a esos endpoints y no se modificó la cuenta. La health no acredita esas funciones.
- **Resultado Módulo 1:** la aceptación del launcher (abrir, reutilizar ventana, maximizar y sin consola residual) queda `VERIFIED`. Módulo 1 permanece `PARTIAL` hasta observar el ciclo semanal real viernes 2026-12-11 15:00 a lunes 2026-12-14 00:00 Ecuador. No se ejecutó ciclo simulado ni se modificaron tareas, MT5 o fuentes de código.
- **Memoria/grafo:** se actualizaron el plan y las relaciones de `docs/AI_MEMORY_GRAPH.md`. `.venv\Scripts\graphify.exe update .` terminó con código 0; índice de código en 1136 nodos/2869 aristas/78 comunidades. La extracción semántica de Markdown no se declara regenerada. Handoff Engram: `conv_0G7tZ-OZ8W9_NjUF7CxB2`.

### Prueba de tarea supervisora — 2026-12-09 20:00 -05:00

- **Preflight y reversión:** health `HEALTHY`, modo `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`, LIVE, frontend listo, MT5 conectado, catálogo 33. MT5 confirmó DEMO, cero posiciones y cero órdenes. `snapshot_state(ROOT)` creó respaldo no secreto de seis archivos en `runtime/ict3-server-lifecycle/backups/20261210T005944_629597Z/`, SHA-256 del manifest `21fcb9d26c78d5c7ccc3e9a03a19c9acee769f9e0d6a0d0b340037fe47c00bf4`; release known-good `c2269758…` presente.
- **Comprobación de la tarea:** `python .\server_lifecycle.py stop` → `ok=true`, `STOPPED`. `Start-ScheduledTask -TaskName ICT3_Server_Supervisor -TaskPath '\'` ejecutó la acción instalada. `Get-ScheduledTaskInfo` mostró última ejecución 2026-12-09 20:00:16 -05:00 y `LastTaskResult=0`; estado `Ready`. El registro de entrada anotó `entry_started` 2026-12-10T01:00:20Z.
- **Integración posterior:** `server_lifecycle.py status` → `ok=true`, `port_8766_open=true`, `revision_matches=true`, `worker_ready=true`; supervisor PID 3220, worker PID 8644. Health estable en 2026-12-10T01:00:57Z: PID 9008, instancia `97e663e0f28c4f8a96adce96c8e33cb3`, `HEALTHY`, motor `LIVE`, frontend listo, MT5 `CONNECTED`, catálogo 33, observe-only y `entry_authorized=false`. Postflight MT5 confirmó DEMO, cero posiciones y órdenes.
- **Límite:** el resultado previo de tarea era `1`; tras el arranque controlado, el resultado actual es `0`. El canal `Microsoft-Windows-TaskScheduler/Operational` está deshabilitado, por lo que no se atribuye causa al resultado histórico. Se verificó la acción de arranque, no el ciclo real viernes-lunes. No se alteró definición/trigger de la tarea, no se enviaron órdenes, no se publicaron cambios.
- **Grafo/memoria:** Módulo 1 y bitácora actualizados; `.venv\Scripts\graphify.exe update .` terminó con código 0 y dejó el índice de código en 1137 nodos/2870 aristas/73 comunidades. Extracción semántica Markdown no regenerada. Handoff Engram `conv_0G7tZ-OZ8W9_NjUF7CxB2` actualizado.

### Gate de calendario, evaluación no disruptiva — 2026-12-10 01:06 UTC

- **Comando:** `tools/ict3_windows_startup_gate.ps1 -Mode WeeklyCycle -CheckOnly -At <ISO -05:00>`; se evaluaron viernes 2026-12-11 15:00 con y sin listener, y lunes 2026-12-14 00:00.
- **Resultados:** viernes con listener → `ReconcileOnly`; viernes sin listener → `WeekendOff`; lunes → `Normal` (la entrada `weekly-cycle` del lunes resuelve a inicio). `-CheckOnly` devolvió la decisión sin lanzar el supervisor ni reconciliar el puerto.
- **Clasificación:** comprobación aislada de lógica/calendario; no es ejecución real del Programador ni acredita el ciclo viernes-lunes. No se modificaron tareas, servicio, MT5 o datos. Módulo 1 sigue `PARTIAL` hasta observar el ciclo real.
- **Grafo/memoria:** añadida la relación `Module1ScheduleGate`. Graphify `update .` terminó con código 0: 1138 nodos, 2871 aristas y 68 comunidades. Handoff Engram `conv_0G7tZ-OZ8W9_NjUF7CxB2` actualizado. La extracción semántica Markdown no se declara regenerada.

### Revalidación previa del ciclo semanal — 2026-12-09 20:13 Ecuador

- **Tareas:** un inventario global filtrado por nombre/acción `ICT3`, `8766`, `SMC3.0` o `server_lifecycle` encontró 12 definiciones relacionadas: las dos tareas M1 están `Ready`, las otras diez `Disabled`. No se encontró duplicado habilitado de las acciones M1. `ICT3_Weekend_Reconcile`: resultado previo `0`, próxima ejecución viernes 2026-12-11 15:00 `-05:00`.
- **Ruta esperada:** `tools/ict3_windows_startup_gate.ps1` selecciona `reconcile-weekend` al viernes 15:00 con listener. El lunes, `tools/run_ict3_supervisor.py weekly-cycle` traduce el día Ecuador a `start`. Comando aislado en `SMC3.0.worktrees/module1-server-20261209`, usando Python fijado del checkout: `python -m pytest -q test_supervisor_entry.py` → **5 passed (0.16 s)**. Esto confirma el mapeo del entrypoint; no acredita disparo real del Programador ni el apagado/reinicio semanal.
- **Health de Eva (2026-12-10T01:13:57Z):** `HEALTHY`, motor `LIVE`, frontend listo, MT5 `CONNECTED`, catálogo 33; `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`; PID 9008, instancia `97e663e0f28c4f8a96adce96c8e33cb3`. La tarea sigue registrada para el viernes; no se ejecutó ni reinició nada en esta comprobación.
- **Resultado:** M1 continúa `PARTIAL` únicamente por la observación del ciclo real viernes-lunes. Sin órdenes, cambios a tareas, publicación ni commit.
- **Grafo/memoria:** Engram actualizado en `conv_0G7tZ-OZ8W9_NjUF7CxB2`; Graphify `update .` terminó con código 0 y reconstruyó el grafo de código en 1140 nodos, 2873 aristas y 63 comunidades. La extracción semántica Markdown no se declara regenerada. `git diff --check` pasó para plan, bitácora y grafo fuente.

### Revalidación operativa del launcher — 2026-12-09 20:18–20:22 Ecuador

- **Aperturas:** el log privado `AppData\Local\ICT3\dda02dddee96f02d\launcher.log` registró `APP_OPENED` a 2026-12-10T01:18:30Z y 01:19:28Z. CUA mostró una sola ventana SMC 3.0, handle `87295816`, con botón `Restaurar` visible (maximizada).
- **Procesos y health:** consulta posterior encontró cero `pythonw.exe` de `ict3_open_app.py` y cero `cmd.exe` de `abrir-smc.cmd`; no quedaron procesos del launcher. Health 2026-12-10T01:22:07Z siguió `HEALTHY`, motor `LIVE`, MT5 conectado, frontend listo, catálogo 33, observe-only y `entry_authorized=false`; PID 9008 e instancia `97e663e0f28c4f8a96adce96c8e33cb3` sin cambios.
- **Alcance:** confirma reuso de ventana, maximización y ausencia de consola residual para dos aperturas consecutivas. El panel muestra que falta el token local; no se usaron los endpoints protegidos. Esto no cambia el pendiente del ciclo real viernes-lunes ni la restricción de la tarea interactiva que no despierta el equipo.
- **Memoria/grafo:** Engram `conv_0G7tZ-OZ8W9_NjUF7CxB2`; `git diff --check` sobre documentos actualizado.
- **Condiciones del ciclo:** inspección de `ICT3_Weekend_Reconcile` a 2026-12-09 20:23 Ecuador confirmó principal `v_jac`, `Interactive`, `StartWhenAvailable=true`, `IgnoreNew`, límite `PT5M`, `WakeToRun=false`; triggers viernes 15:00 y lunes 00:00 `-05:00` habilitados. Se mantiene la tarea sin cambios. Observación en el límite requiere equipo encendido y sesión interactiva; no se infiere ejecución de los triggers de logon/desbloqueo/reanudación.
- **Energía del sistema (2026-12-09 20:27 Ecuador):** `powercfg /query SCHEME_CURRENT SUB_SLEEP RTCWAKE` → plan Equilibrado; AC `Important` (temporizadores internos), DC `Disabled`. Como la tarea también tiene `WakeToRun=false`, no se espera un despertar programado. No se modificó configuración global. El ciclo exacto solo se observa si el equipo permanece despierto y con sesión iniciada.

## Módulo 1 — segunda apertura observada — 2026-12-09 20:50 -05:00

Estado: **PARCIAL**. Se revalidó el launcher de escritorio mediante una apertura controlada desde Explorer, sin reiniciar ni cambiar la instancia del servicio.

- `C:\Users\v_jac\AppData\Local\ICT3\dda02dddee96f02d\launcher.log` registró `APP_OPENED`, `weekly_state=NORMAL`, a `2026-12-10T01:47:53.866333Z`.
- CUA observó una sola ventana SMC 3.0, handle `87295816`, con botón `Restaurar` (maximizada). La consulta de procesos limitó por nombre `pythonw.exe`/`cmd.exe` y coincidencia con launcher; resultado: cero procesos residuales.
- Health `http://127.0.0.1:8766/api/health`, observado 2026-12-10T01:48:26Z: `HEALTHY`, motor `LIVE`, frontend listo, MT5 `CONNECTED`, catálogo 33, `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`; PID `9008`, instancia `97e663e0f28c4f8a96adce96c8e33cb3`. La identidad de PID e instancia coincide con la lectura anterior a la apertura.
- `Get-ScheduledTaskInfo -TaskName ICT3_Weekend_Reconcile`: `Ready`, último resultado 0, próximo disparo viernes 2026-12-11 15:00 `-05:00`; `WakeToRun=false`, principal interactivo `v_jac`. En esa lectura no se cambió la tarea; el ajuste posterior de activación se documenta en la entrada siguiente.

La apertura idempotente/maximizada y sin consola residual queda **VERIFICADA** nuevamente. El criterio de ciclo semanal sigue **PENDIENTE** hasta observar la ejecución real del viernes y la reapertura real del lunes; Eva debe permanecer encendida con la sesión interactiva disponible. Próximo paso: comprobar el registro del disparo del viernes y, luego, el del lunes, sin simularlos.

## Módulo 1 — corrección de activación de tarea semanal — 2026-12-09 20:52 -05:00

Estado: **PARCIAL**. Se corrigió una limitación de `ICT3_Weekend_Reconcile` dentro de la autorización de reparación de tareas, sin reiniciar ni alterar el servicio ICT3.

- Preflight: health `HEALTHY`, `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`, PID `9008`, instancia `97e663e0f28c4f8a96adce96c8e33cb3`; lectura previa a las 20:48 Ecuador confirmó `WakeToRun=false`.
- Antes del cambio se exportó la definición existente a `C:\Users\v_jac\AppData\Local\ICT3\module1-backups\ICT3_Weekend_Reconcile_pre_wake_20261209_205245.xml`.
- Se aplicó `Set-ScheduledTask -TaskName ICT3_Weekend_Reconcile -Settings $settings` con `WakeToRun=true`. Verificación posterior: `Ready`, `WakeToRun=true`, `StartWhenAvailable=true`, `IgnoreNew`, `LastTaskResult=0`, siguiente ejecución viernes 2026-12-11 15:00 `-05:00`; principal interactivo `v_jac` y disparos de viernes/lunes preservados.
- `powercfg /query SCHEME_CURRENT SUB_SLEEP RTCWAKE`: Balanced permite solo temporizadores de reactivación importantes conectado a corriente (`AC=2`) y los deshabilita con batería (`DC=0`). No se modificó el plan de energía. Health se reconsultó a 2026-12-10T01:55:28Z: `HEALTHY`, `LIVE`, frontend listo, MT5 `CONNECTED`, catálogo 33 y guardas intactas; PID `9008` e instancia `97e663e0f28c4f8a96adce96c8e33cb3` sin cambio.

El ajuste mejora la posibilidad de ejecución exacta en corriente AC, pero no certifica el ciclo. Eva debe permanecer conectada a AC y con la sesión interactiva iniciada. El criterio continúa **PENDIENTE** hasta observar la tarea real del viernes 15:00 y el inicio real del lunes 00:00; no se usarán simulaciones como sustituto.

## Seguimiento de evidencia del ciclo real — 2026-12-09 21:01 -05:00

Estado: **PARCIAL**, en espera verificada del disparo futuro. `ICT3_Weekend_Reconcile` sigue `Ready`, `WakeToRun=true`, `LastTaskResult=0`; `Get-ScheduledTaskInfo` informa próximo disparo viernes 2026-12-11 15:00 `-05:00`. La última ejecución 2026-12-09 15:24:25 fue martes, no demuestra el ciclo semanal. Health de Eva a 2026-12-10T01:58:39Z: `HEALTHY`, `LIVE`, frontend listo, MT5 `CONNECTED`, catálogo 33, `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`, PID `9008`/instancia `97e663e0f28c4f8a96adce96c8e33cb3`.

El canal de eventos `Microsoft-Windows-TaskScheduler/Operational` está deshabilitado. No se habilitó para evitar registrar globalmente tareas ajenas. Se acreditará la ruta con la hora/resultado de `Get-ScheduledTaskInfo`, el `entry_started`/`entry_returned` coincidente en `runtime/ict3-server-lifecycle/supervisor-entry.log`, el resultado de `server-lifecycle` y health. `windows-startup-gate.log` solo escribe las ramas de descanso/errores; no se tomará su ausencia como fallo de una ruta normal. La entrada del viernes debe evidenciar reconciliación/cierre y la del lunes el `start` con health restablecido. No se ejecutaron tareas manualmente ni simulaciones en Eva.

## Invocación controlada de ICT3_Weekend_Reconcile — 2026-12-09 21:05 -05:00

Estado: **PARCIAL**. Para despejar la discrepancia entre `LastRunTime` y el log, invoqué una vez la tarea registrada en miércoles bajo la autorización de prueba controlada.

- Preflight: health `HEALTHY`, `weekly_state=NORMAL`, `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`; PID `9008`, instancia `97e663e0f28c4f8a96adce96c8e33cb3`.
- `Start-ScheduledTask -TaskName ICT3_Weekend_Reconcile`; resultado observado: `LastRunTime=2026-12-09 21:05:13 -05:00`, `LastTaskResult=0`, estado `Ready`, `WakeToRun=true`, próximo disparo viernes 2026-12-11 15:00.
- El código actual de `tools/ict3_windows_startup_gate.ps1` elige `NoWeeklyAction` en miércoles para `WeeklyCycle` y sale antes de `run_ict3_supervisor.py`; por eso esta invocación no produce `entry_started` y no toca el worker. Health posterior mantuvo `HEALTHY`, `LIVE`, frontend listo, MT5 `CONNECTED`, catálogo 33 y exactamente el mismo PID/instancia y guardas.

Clasificación: **prueba operativa manual, no ciclo semanal programado**. El resultado no prueba ni reemplaza el cierre del viernes ni el inicio del lunes. `ICT3_Weekend_Reconcile` conserva el siguiente disparo viernes 15:00 `-05:00`.

## Preflight de sesión interactiva antes del disparo — 2026-12-09 21:12 -05:00

Estado: **PARCIAL**, ciclo semanal futuro. `quser` confirmó `v_jac` activo en la consola; la tarea conserva principal interactivo, `Ready`, `WakeToRun=true` y próxima hora viernes 2026-12-11 15:00 `-05:00`. `Win32_Battery` no reportó batería instalada. `powercfg /query SCHEME_CURRENT SUB_SLEEP RTCWAKE` reporta Balanced AC `Important` (2), DC `Disabled` (0). `powercfg /waketimers` fue rechazado por requerir consola elevada; no se elevó ni se intentó bypass. Health sigue `HEALTHY`, `NORMAL`, `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`. Esta observación confirma la sesión interactiva actual, no garantiza que siga iniciada hasta el ciclo ni demuestra el despertar real. Próximo paso: observar el disparo registrado y correlacionarlo con logs y health; mantener el estado **PARTIAL** hasta completar también el lunes.

## Preflight de energía y tarea programada — 2026-12-09 21:21 Ecuador

powercfg /query SCHEME_CURRENT SUB_SLEEP STANDBYIDLE confirmó suspensión por inactividad deshabilitada (0 segundos/Nunca) en AC y DC. powercfg /lastwake no tiene historial. powercfg /requests requiere consola elevada; respeté la restricción y no elevé. ICT3_Weekend_Reconcile está Ready, WakeToRun=true, próximo viernes 11-dic 15:00 -05. Health a 02:21Z: HEALTHY, LIVE, MT5 conectado, catálogo 33 y guardas observe-only. Este preflight no sustituye el disparo real viernes/lunes; estado PARTIAL.
## Corrección del acceso local sin token — 2026-12-10 08:12 Ecuador

- **Causa y procedencia:** `git show 108ce21` fecha el endurecimiento de la API local al 2026-12-07 17:32 -05. El commit añadió token Bearer y ACL del archivo, y `app.js` empezó a pedirlo al abrir el panel para `/api/journal`, `/api/notes` y `/api/sync`. La nota histórica en Engram fue creada por el agente `github-copilot` para corregir endpoints loopback sin autenticación; en el registro recuperado no aparece una solicitud tuya para introducir el diálogo.
- **Revisión de GitHub:** la lista REST devolvió 13 ramas. La barrera existe en seis (`consolidate/ict3-integral-20261207`, `fix/ict3-server-lifecycle`, `fix/ict3-session-certification-20261208`, `main`, `report/gpt-blockers-20261209`, `reports/ict3-partial-20261208`) y no aparece en siete. La consulta fue solo lectura; no se creó rama, commit, PR, push ni ejecución de Actions.
- **Cambio local:** retiré generación/lectura del token, configuración ACL solo para el token, gate Bearer del servidor, diálogo y encabezado `Authorization` del frontend. Se conserva binding exclusivo a `127.0.0.1`, validación exacta de `Host` y `Origin` local obligatorio para POST. No cambian la guarda de trading ni los archivos de órdenes.
- **Pruebas en copia aislada:** `pytest -q test_smc_security.py test_server_health.py test_server_lifecycle.py test_supervisor_entry.py test_desktop_launcher.py` = **57 passed, 4 skipped**; `node --check app.js` PASS; `python -m py_compile smc.py` PASS. En el checkout local se repitió la misma suite (**57 passed, 4 skipped**) y `git -c core.whitespace=cr-at-eol diff --check` PASS, con advertencias de futura conversión LF→CRLF en documentos existentes.
- **Aplicación local controlada:** guardé copia de `smc.py`, `app.js` y `test_smc_security.py` en `AppData\Local\ICT3\backups\local_access_token_removal_20261210_080635`. `server_lifecycle.py restart` primero se rechazó porque esperaba la revisión aprobada anterior; no se forzó el proceso. `server_lifecycle.py reload` sí ejecutó la ruta de predeploy y dejó `RUNNING` con revisión `sha256:72ce898fa0073e203bad6a705cb4baf12ac2e10332487f164289373e748c6250`. Health directo: `HEALTHY`, motor `LIVE`, MT5 `CONNECTED`, catálogo 33, `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`, PID 8816, instancia `0cc1a091419b4a8f8de95b39e999e7a0`. `app.js` servido respondió 200 sin prompt/Authorization; `GET /api/notes` sin token respondió 200. El supervisor registró `worker_started` y `known_good_release_updated`.
- **Limitación de limpieza:** `%LOCALAPPDATA%\SMC3.0\http-token` existe, pero el código activo ya no lo consulta. El intento de eliminar solo ese archivo fue rechazado por revisión automática de comandos; no leí ni expuse su contenido. Se conservó el archivo en su ACL actual.
- **Estado ICT3:** las guardas siguen activas y no se ejecutaron órdenes. `ICT3_Weekend_Reconcile` sigue `Ready`, próxima ejecución viernes 2026-12-11 15:00 -05; última ejecución manual miércoles 2026-12-09 21:05:13 -05, no equivalente al ciclo real. El Módulo 1 sigue **PARCIAL** hasta observar viernes y lunes programados. Tras este reload, refrescar la página local una vez para cargar el `app.js` nuevo.

## Reinicio controlado del servidor — 2026-12-10 08:22 Ecuador

- **Precondición:** antes del reinicio, health `HEALTHY`, motor `LIVE`, MT5 `CONNECTED`, `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`; supervisor `RUNNING`; `weekly_state=NORMAL`. La tarea semanal seguía pendiente para viernes 11-dic 15:00 -05.
- **Comando:** `.venv\Scripts\python.exe server_lifecycle.py restart`; resultado `ok=true`, código 0, backup de estado con seis archivos en `runtime\ict3-server-lifecycle\backups\20261210T132209_852270Z`.
- **Resultado posterior:** health repetido confirmó `HEALTHY`, motor `LIVE`, MT5 `CONNECTED`, catálogo 33, guardas intactas; supervisor `RUNNING`; nuevo PID 1292, instancia `b99c4f7e48144db1bc0faff4d74603b5`, revisión `sha256:72ce898fa0073e203bad6a705cb4baf12ac2e10332487f164289373e748c6250`.
- **Alcance:** reinicio solicitado por el usuario, controlado y verificado; no se ejecutaron órdenes ni la tarea semanal. El Módulo 1 sigue **PARCIAL** hasta observar el ciclo real viernes-lunes.


## 2026-12-10 08:39 Ecuador — Auditoría local del pipeline de Nueva York

- **Estado:** `PARTIAL`; no se certifica Módulo 2 completo. No se ejecutaron pruebas ni publicación.
- **Eva ahora:** `/api/health` respondió `HEALTHY`, motor `LIVE`, frontend listo, MT5 `CONNECTED`, catálogo 33, `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`; revisión activa `sha256:72ce898f…`. Esto descarta una caída actual del servidor como causa de ausencia del snapshot, pero no prueba salud durante el corte anterior.
- **Puntero/artifactos:** `reports/ict3_newyork/latest.json` local apunta al `2026-12-01`, commit verificado `6d364ef…`, 202 archivos. Existe una carpeta `local_recovery` del 8-dic, pero no es publicación canónica y no actualiza `latest.json`.
- **Confirmación remota:** lectura de `main` por GitHub confirmó el mismo puntero al `2026-12-01` (blob `8604a44…`, `VALIDATED/PASS`, 202 archivos). El PR #3 fue leído abierto y `mergeable=false`; no se fusionó.
- **Pipeline del checkout:** `tools/london/run_daily.py` solo calcula corte `Europe/London` y usa `reports/ict3_london`; el wrapper `ejecutar_londres.cmd` invoca ese runner. No hay runner New York en el checkout. Las tareas de Londres `ICT3_Londres_0815*` y `ICT3_Londres_0830*` están deshabilitadas; no se encontró tarea de captura Nueva York. Resultado: no hay disparador local activo que lleve NY de captura a publicación.
- **PR #3 (HEAD `75c1d992`, abierto, no fusionable):** aporta `session_schedule.py`, `session_dispatch.py` y certificación común que modela Nueva York; el registro de tareas es un paso aparte/no ejecutado. `run_daily.py` sigue pasando por `export_london` y `motor_smc.instrumentos.MT5_SYMBOLS`. Su resolución añadida cubre tres alias explícitos de índices, pero deja UKOUSD/USOUSD sin alias ni proveedor alternativo. No integra Dukascopy al corte live.
- **Causa raíz:** doble brecha de implementación/operación: no existe una tarea NY habilitada que invoque el despachador, y la ruta compartida no puede certificar/exportar Brent/WTI desde Dukascopy; la certificación de PR #3 los bloquea si faltan en MT5. La salud actual de Eva no corrige ninguna brecha.
- **Duplicados/riesgo operativo:** se observaron seis tareas de Londres históricas/regulares, todas deshabilitadas; hay nombres separados para BST/GMT y 08:15/08:30. No se alteraron. No se afirmó ausencia global de duplicados fuera del filtro ICT3.
- **Contraste adicional:** PR #3 informa 262 pytest y 186 unittest históricos; no se reejecutaron. No se activó GitHub Actions ni se publicó.
- **Siguiente paso:** integrar la procedencia de Dukascopy dentro de la certificación 33/33 y 132 combinaciones, añadir runner/tareas NY idempotentes con zona IANA, probar localmente ambos cortes y lectura remota; luego observar 10/10 sesiones aprobadas antes de declarar recurrencia.

## 2026-12-10 10:43 Ecuador — Backfill histórico aislado ICT 3.0 (01–10 dic)

- **Objetivo:** recuperar snapshots históricos perdidos de Asia, Londres y Nueva York para 2026-12-01 → 2026-12-10 con el motor ICT 3.0 existente, sin tocar producción.
- **Estado:** `PARTIAL` (no 100% de recuperación). 21/24 cortes reconstruidos y validados; 3 cortes `UNRECOVERABLE` por ausencia de datos en el archivo autorizado.
- **Aislamiento:** todo el trabajo en `MT5-POI-Compartido/recovery_ict3_historical/`. No se publicó, no se hizo push/merge, no se cambiaron tareas ni `latest.json`, no se reinició el servidor, cero órdenes (ni DEMO). Health de Eva: `HEALTHY`, motor `LIVE`, MT5 `CONNECTED`, catálogo 33, `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`.
- **Inventario previo:** Londres 08:15 en 01,02,08,09 dic (08 es además recovery local); Londres 08:30 solo 01 dic; NY 08:15 en 01 dic (+ recovery local 08 dic); Asia solo 11-30. El programador canónico (`session_schedule.py` @77e7cf8) define london_0815, london_0830 y newyork_0815; Asia es ventana reconstruida no programada.
- **Motor:** `ict.REVISION=f453bf2a9d35997cec774048a7ead25237399ac9`, contrato `0.2-research`, perfil D1/H4/H1/M15, offset de reloj broker +7200 s verificado.
- **Datos:** archivo local 2 años existente (`datasets/ict3_history_2y_...`), MT5 31 instrumentos + Dukascopy UKOUSD/USOUSD. Warm-up 551 velas/TF; ventanas causales con vela terminal a cero; sin M5/M1; sin velas fabricadas.
- **Evidencia válida:** 21 `HISTORICAL_REPLAY` (8 días hábiles × 3 sesiones menos 10 dic), 33/33 instrumentos, validación PASS por manifiesto con SHA-256. El replay del 9 dic reprodujo el `snapshot_id` original `london0815_20261209_1796804100_ba6b12adc7` idéntico al de producción. Adaptador aislado de un solo llamado al motor verificado byte-idéntico al enfoque fiel de 4 llamados (`test_optimized.py`).
- **Bloqueo / causa raíz 3 cortes:** el archivo autorizado termina `2026-12-09T16:00` (reloj MT5) = 14:00Z real; los cortes del 10 dic ya vencieron pero no hay velas. Clasificados `UNRECOVERABLE` / `NO_SOURCE_DATA`, con escalado de adquisición de datos. No se sustituyeron velas. Fin de semana 05–06 dic excluido.
- **Certificación:** `recovery_ict3_historical/CERTIFICACION.json` y `MATRIZ_RECUPERACION.md`; 21 replay PASS, 3 sin datos, 0 FAIL estructurales.
- **Capacidad permanente:** `replay_historical.py` reutilizable e idempotente (rango/sesión personalizados, detección de faltantes, resume, `--force`), con `certify_recovery.py` y documentación en `README_CAPACIDAD_RECUPERACION.md`. Aislada de producción; no desplegada.
- **Siguiente paso:** autorizar adquisición de velas del 10 dic (MT5/Dukascopy) y ejecutar `--session/--date --force` para esos 3 cortes; integrar Dukascopy al corte live (M2) y observar el ciclo real viernes-lunes (M1) para cerrar módulos.
- **Contrato de memoria:** consultados Engram (1 observación previa) y Graphify (1137 nodos) al inicio; cierre registrado aquí, en AI_MEMORY_GRAPH.md y Engram.

## 2026-12-10 11:07 Ecuador — Hex (dictado local) y MCP en OpenCode

- **Objetivo:** instalar Hex tras revisar el instalador remoto, usarlo como dictado voz→texto en OpenCode y exponer sus reuniones grabadas a los agentes mediante MCP local.
- **Estado:** `VERIFIED` para instalación y conexión MCP; `PARTIAL` para evidencia de contenido (todavía no hay reuniones grabadas).
- **Cambios:** `install-windows.ps1` se descargó sin ejecutarse y después se ejecutó con consentimiento explícito. Hex 3.7.0 quedó en `%APPDATA%\hex\versions\3.7.0\`, con acceso directo en Menú Inicio y `%APPDATA%\hex\bin` en el PATH de usuario. Se creó `opencode.json` en la raíz de `MT5-POI-Compartido` con el servidor local `hex` (`type=local`, `hex.exe mcp`, `protocol=legacy`). Hex se inició con `hex start`.
- **Evidencia:** `hex.com --version` devolvió `hex 3.7.0`; el instalador informó `Installed Hex 3.7.0`; el entorno expuso `tools.hex.*` (`list_meetings`, `search_transcripts`, `get_chapters`, `get_meeting_notes`, `get_transcript`) y `tools.hex.list_meetings({})` respondió `No meetings match.` sin error de conexión.
- **Limitaciones:** el CLI `opencode` no está en el PATH de la shell, por lo que la configuración se escribió directamente en `opencode.json` y la verificación se hizo por el registro de herramientas MCP, no con `opencode mcp list`. Engram al inicio devolvió `project_transition_conflict` (git selecciona `mt5-poi-compartido`, el historial está bajo `smc3.0`); `mem_search` con `project=smc3.0` no encontró memorias previas. Graphify Cloud solo indexa `Proyecto_DICOM_ZIP` y `SENTINEL_GRID_SYSTEM`; este repo no está en el grafo remoto. El servidor MCP de Hex es de solo lectura y sus instrucciones describen llamadas capturadas localmente; en Windows solo se confirma conexión y esquema, sin reuniones para probar la lectura de transcripciones. No se transcribió ni guardó contenido privado en Engram ni en el repo.
- **Siguiente paso:** grabar una reunión de prueba en Hex y repetir `list_meetings`/`get_transcript` para verificar el flujo completo; comprobar el estado conectado en `/mcps` desde la UI; decidir si el servidor debe ser global en vez de exclusivo de este workspace.
- **Contrato de memoria:** consultados `CONTRATO_MEMORIA_IA.md`, `AI_MEMORY_GRAPH.md`, Engram y Graphify; cierre registrado aquí, en `AI_MEMORY_GRAPH.md` y Engram.
# 2026-12-10 — Criterio B4 para certificación histórica

- **Objetivo:** resolver la decisión de M4/B4 y revisar todas las ramas remotas de GitHub.
- **Estado:** `PARTIAL` — política escrita, verificador local existente reutilizado y 13 pruebas reproducidas; calendario histórico, cuarentena de replay y restauración offline determinista pendientes. No declarar M4 certificado.
- **Cambios:** procedimiento en inglés `docs/ict3/B4_HISTORICAL_CERTIFICATION_PROCEDURE.md`; referencia añadida al plan M4. No se alteraron datos originales, producción, ramas remotas ni se descargó histórico.
- **Ramas GitHub:** inventariadas las 15 ramas remotas existentes al 2026-12-10. Ninguna contiene el reporte B4 salvo `report/gpt-blockers-20261209`; `ict3_oos.py` comparte el mismo blob `8b254966` en 14 ramas y la rama NY usa `c7bf288b`, sin política B4. Ninguna de las otras ramas añade el procedimiento. La rama local `recovery/ict3-historical-20261210` no aparece entre las ramas remotas.
- **Archivo local (solo lectura):** manifiesto `PARTIAL / COMPLETE / REVIEW_REQUIRED`, rango `[2024-12-09, 2026-12-10)`. El verificador aislado `4e88fb4` devolvió `integrity=PASS`, 3.284/3.284 archivos y 2.143.909 filas, `coverage=PARTIAL`, 18.317 intervalos > paso nominal y 16 >7 días. Detectó dos velas Dukascopy H4 abiertas al crear el manifiesto (UKOUSD y USOUSD: abren 12:00Z, cierran 16:00Z; creación 14:33:47Z), por lo que replay UTC queda `INELIGIBLE`. Los huecos crudos no se clasificaron por calendario. MT5 carece de offset histórico probado; +7200 s solo está fechado al 2026-12-09.
- **Ramas y pruebas:** 15 cabezas remotas enumeradas y comparadas con `origin/main` en los paths B4; el reporte B4 solo existe en `report/gpt-blockers-20261209`; ninguna rama remota contiene el procedimiento nuevo. La rama local aislada `codex/module3-historical-certification-20261209` no es remota; sus 13 pruebas se reprodujeron (`13 passed`).
- **Memoria y grafo:** Engram search devolvió el handoff M4 anterior; el contraste actual se hizo contra el archivo local. Graphify `update .` terminó (1142 nodos, 2850 aristas, 67 comunidades) y el query encuentra el nodo B4. El grafo de código no extrae semántica Markdown.
- **SHA-256 manifiesto fuente (solo lectura):** `caaf8ea7cc9af4aa42524d0c25d79311c260b2dd846c56147e8611b2f105f601`.
- **Siguiente paso:** implementar el certifier aislado y los casos especificados en el procedimiento; resolver calendario/offset con evidencia fechada; tras ello repetir inventario y restauración offline. No sustituir huecos MT5 con Dukascopy.

# 2026-12-11 — Nueva adquisición histórica y catálogo de datos

- **Objetivo:** sustituir la ruta de trabajo del histórico sin perder la versión anterior y dejar trazabilidad para cambiar de proveedor/servidor en el futuro.
- **Estado:** integridad de archivos `PASS`; certificación histórica B4 `PARTIAL`; replay UTC `UNVERIFIED`.
- **Decisión del usuario:** conservar MetaQuotes para sus 31 instrumentos y Dukascopy solo para Brent/WTI; rango de dos años. La adquisición va del 2024-12-11 inclusive al 2026-12-11 exclusivo, solo D1/H4/H1/M15.
- **Archivo:** 3.284 CSV, 2.141.039 filas, 160.005.276 bytes. MT5: 1.993.807 filas; Dukascopy: 147.232. Manifest SHA-256 `69c8019b8c3474f9546cea97ef7273487067ed53862cda344ac818e232f4b0dc`. Verificación independiente archivada en `reports/ict3_history_2y_2024-12-11_2026-12-11/verify_ict3_history.json` (SHA-256 `200f2cb1b2a11c71ca4a1f76a4529cea1bb616d6bfbbc30235cfafd034bd35aa`). Resultado: 18.319 gaps brutos mayores al paso nominal y 16 huecos >7 días, principalmente contratos de índices MT5; no se rellenaron ni mezclaron proveedores. Calendario histórico versionado pendiente; por eso no se certifica replay estratégico.
- **Trazabilidad:** catálogo `datasets/ict3_history_catalog.json`; procedimiento `docs/ict3/HISTORIAL_DATOS_Y_CAMBIO_PROVEEDOR.md`; config/adaptador `tools/london/history_sources.json` y `tools/london/archive_two_years.py`. Cada versión nueva requiere recibo, rango/ruta únicos, hash y proveedor explícito. El archivo antiguo permanece en `datasets/legacy_unverified/`.
- **Límites:** no cambió M2 live, servidor, tareas programadas, publicaciones ni órdenes. Una adquisición histórica no demuestra operación en vivo.
- **Siguiente aceptación B4:** aportar calendario versionado/efectivo para MT5 por contrato y periodo; explicar o excluir los 16 huecos >7 días y clasificar intervalos restantes; producir inventario aceptado/rechazado/no verificado y completar restore/replay causal aislado con velas cerradas. M2 sigue independiente.

## 2026-12-11 — Seguimiento de la captura M2 tras la ventana NY
- **Estado:** `PARTIAL / NO CERTIFICADO`; sin crédito retroactivo. Londres 03:20/03:40 y Nueva York 08:16/08:30 Ecuador: los cuatro resultados del Programador fueron 2. Capturas `CAPTURE_FAILED` y lectores `CANONICAL_BLOCKED`; `advance_gpt=false`.
- **Causa raíz verificada:** el dispatcher real ejecuta `tools/london/run_daily.py` con `--repo` y `--engine-root` apuntando al runtime canónico `C:\Users\v_jac\.codex\worktrees\ict3-session-runtime\SMC3.0`. En `ict.py`, `engine()` exige el checkout ICT2 real en `motor_smc/fuentes/ict2` con HEAD separado en `f453bf2a9d35997cec774048a7ead25237399ac9`. Ese directorio no existe en el runtime; la captura falla con `Falta la revisión de ICT 2.0 indicada en el README`.
- **Etapa remota:** puntero London sigue en 2026-12-09 (`VALIDATED`, 190 archivos); New York sigue en 2026-12-01 (`VALIDATED`, 202 archivos). No se publicó snapshot del 11-dic.
- **Preflight aislado:** candidato `C:\Users\v_jac\.codex\worktrees\ict3-m2-preflight-20261211\SMC3.0`; checkout upstream aprobado en el pin exacto y HEAD Git real detached. La ruta real de `ict.engine()` cargó cinco componentes en un proceso Python fresco; guardia MT5 verificó cero inicializaciones. Sin captura, publicación ni órdenes. Receta reversible: `ICT2_PIN_PREFLIGHT_CANDIDATE.md` en ese checkout. Producción, tareas, cuenta y reloj permanecieron intactos.
- **Siguiente paso seguro:** después de revisar el candidato, provisionar solo el subdirectorio exacto del pin en el runtime y verificar nuevamente el mismo camino de despacho antes de la siguiente ventana; rollback únicamente de ese subdirectorio tras comprobar ruta, HEAD, remote y limpieza. No falsificar `.git/HEAD`.
- **Riesgo independiente de lunes:** investigar contra feed real fechado el tratamiento de archivo ausente/0 bytes Brent M15 dominical antes de la vela Brent del lunes 01:00 UTC; WTI inicia domingo 23:00 UTC. Encabezado sin barras no prueba cierre. No relajar la vela final ni sustituir feed. No explica el bloqueo ICT2 del viernes.

## 2026-12-11 08:50 Ecuador — Investigación de los huecos de índices

- **Objetivo:** comprobar si la historia faltante de DE40, US30, US500 y USTEC puede recuperarse sin alterar procedencia.
- **MT5 del mismo servidor:** consulta de solo lectura a MetaQuotes-Demo DEMO, terminal build 6389, para los 16 tramos exactos D1/H4/H1/M15. Resultado: cero barras en los 16; recibo en eports/ict3_gap_recovery_2026-12-11/mt5_same_server_probe.json (SHA-256  18b1994de50d8a9128d666aa8f1904fb3bfb7b789ee634423822dc300240b08). No se cambió la cuenta ni se colocaron órdenes.
- **Referencia externa:** Dukascopy devolvió 16 CSV y 25.396 barras bid para los cuatro índices entre 2025-07-15 y 2025-09-10 UTC. Se preservaron con hashes en datasets/reference_dukascopy_indices_2025-07-15_2025-09-10/manifest.json (SHA-256  3b54954ee6ae8d6b2f29952340e178fd5eff20043f9aef12609c3b5d267044b), con estado REFERENCE_ONLY_NOT_MT5_GAP_FILL en el catálogo. En 723 aperturas coincidentes observadas alrededor de los bordes, cero cierres fueron idénticos a MT5; son contratos/feed de proveedor distinto.
- **Resultado:** los 16 huecos MT5 siguen abiertos y B4 PARTIAL. No se mezclaron series, no se cambió el dataset activo ni se habilitó replay. La referencia permite contrastes descriptivos separados.
- **Siguiente aceptación:** obtener barras del mismo MetaQuotes-Demo y mismo contrato para esos tramos, con recibo/hash, o mantenerlos excluidos. Si se decidiera estudiar Dukascopy como fuente estratégica nueva, exigir contrato, horarios/calendario históricos, precios, validación causal y replay independiente; nunca etiquetarlo como MT5.

## 2026-12-11 09:20 Ecuador — Actualización de Page plan ICT 3.0

- **Objetivo:** contrastar el Page «Plan de implementación y validación ICT 3.0» del espacio Seguimiento de trading con páginas fuente y GitHub `vjack666/SMC3.0`; actualizar backlog, evidencia y cinco prioridades.
- **Estado:** `PARTIAL`; Page actualizada con corte 2026-12-11 09:15 Ecuador. Se separó IMPLEMENTADO / PROBADO / PENDIENTE DE VERIFICAR y se documentaron tareas de flujo MT5→motor→snapshot, cobertura/publicación, recurrencia, informes D1/H4/H1/M15, macro y certificación histórica.
- **Evidencia:** GitHub `main` consultado en `6dd8c7f`; PR #2–#8 revisados y archivos del plan/estado/bitácora/latest consultados. El registro local del 11-dic muestra cuatro tareas de sesión con `CAPTURE_FAILED` y lecturas `CANONICAL_BLOCKED`; causa: runtime sin checkout ICT2 fijado `f453bf2a9d35997cec774048a7ead25237399ac9`. El preflight aislado carga el pin, sin captura ni publicación. London latest sigue 09-dic y NY 01-dic. No se ejecutaron pruebas ni se modificaron runtime/tareas/datos.
- **Escritura externa:** Page guardada y releída; 19 bloques, con estado, tabla priorizada y sección de cinco acciones.
- **Limitaciones:** las pruebas CI/offline y diagnósticos 33/33–132/132 no certifican captura LIVE, publicación ni recurrencia. B4 sigue PARTIAL. El espacio conserva las páginas fuente enlazadas.
- **Siguiente paso:** revisar/provisionar con cuidado el pin ICT2 exacto en el runtime, comprobarlo mediante el dispatcher real y observar próximos canarios; exigir lectura remota positiva antes de iniciar 10/10.

## M1 — incidente de circuito abierto y borde semanal pendiente (2026-12-11 09:11 Ecuador)

- **Estado observado en Eva:** health no disponible y puerto 8766 cerrado; supervisor `CIRCUIT_OPEN`, sin PID worker, revisión activa igual a esperada. Estado final conocido del worker: motor LIVE, MT5 UNAVAILABLE / `MT5ConnectionError`, guardas `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`. No se reinició ni se consultó una API que pudiera abrir MT5.
- **Correlación:** log de terminal `20261211.log`: desconexión de MetaQuotes-Demo 03:56:59; autorización 04:04:53 y modo DEMO habilitado 04:04:54; pérdida 04:06:20; autorización 04:06:22; desconexión 08:45:43 y autorización 08:46:09, modo DEMO habilitado 08:46:10 (horas Ecuador). No se conoce la causa subyacente de las pérdidas de conexión.
- **Cuenta/sesión (solo booleanos):** login y servidor coinciden con `data/cuenta.json`; servidor MetaQuotes-Demo; evidencia DEMO; un terminal, ruta configurada, sesión 1 y consola activa. No se reveló ni registró el login ni contraseña.
- **Tarea:** `ICT3_Weekend_Reconcile` habilitada, estado Ready, próxima ejecución 2026-12-11 15:00 Ecuador; última ejecución 2026-12-09 21:05:13, resultado 0. Solo lectura, no se alteró.
- **Decisión:** sin recuperación; el circuito abierto es barrera de revisión local. En `server_lifecycle.py`, `START`/`OPEN-APP` pueden iniciar un worker si no hay uno vivo; invocarlos no es un rearme seguro documentado y eludiría la barrera. No se detuvo ni inició proceso, no se abrió MT5, no se cambiaron ACL/tareas/scripts ni se enviaron órdenes.
- **Aceptación M1:** permanece PARTIAL. Dot debe conservar evidencia del disparo real de viernes 15:00 y lunes 00:00 Ecuador. `WEEKEND_OFF` con worker previamente ausente no demuestra cierre; lunes requiere ejecución por trigger registrado, instancia nueva saludable y guardas de no órdenes. No mezclar con M2.

## M1 — barrera aislada para CIRCUIT_OPEN (2026-12-11 09:22 Ecuador)

- **Hallazgo:** en la copia de trabajo de M1, `_handle()` aceptaba `START`/`OPEN-APP` sin worker aun cuando el supervisor estaba `CIRCUIT_OPEN`; también había caminos `RESTART`/`RELOAD`. En Eva no se invocó ninguna acción.
- **Cambio aislado:** `SMC3.0.worktrees/module1-server-20261209/server_lifecycle.py` ahora responde rechazo para esas cuatro acciones en circuito abierto y conserva estado/error; no añade una acción de rearme ni altera el circuito. Se creó el archivo separado `test_circuit_open_gate.py` para evitar sobrescribir cambios previos en `test_server_lifecycle.py`.
- **Pruebas:** `pytest -q -p no:cacheprovider test_circuit_open_gate.py test_server_lifecycle.py test_supervisor_entry.py` → 44 PASS, 2 SKIP. `git -c core.whitespace=cr-at-eol diff --check -- server_lifecycle.py test_circuit_open_gate.py test_server_lifecycle.py` → PASS. Graphify en el worktree → 1.115 nodos, 2.877 aristas, 57 comunidades.
- **Límites:** solo worktree aislado; sin commit, integración, deploy, restart, cambios en Eva/tareas/ACL, acceso MT5 o órdenes. No se validó GUI/launcher en este turno. M1 sigue PARTIAL: recuperación real segura aún no disponible; esperar evidencia Dot de cierre viernes 15:00 y arranque del trigger real lunes 00:00 Ecuador en instancia nueva saludable. No aceptar WEEKEND_OFF como cierre cuando ya estaba caído.

## 2026-12-11 10:06 Ecuador — Requisito de adaptación al cambio de entorno

- **Decisión del usuario:** cuando cambien computadora, terminal, cuenta DEMO, broker/servidor o proveedor, ICT 3.0 debe adaptarse al nuevo entorno en lugar de detenerse por una diferencia de perfil.
- **Cambio documental:** añadido Módulo 7 pendiente al plan maestro, con perfil/fingerprint versionado, detección de drift, reconstrucción de mapeos, reloj y cobertura, continuidad para símbolos compatibles, segmento separado y trazable para fuente nueva, estado parcial para diferencias localizadas y no mezcla de históricos.
- **Límites:** adaptar no autoriza cuentas REAL, no elimina `OBSERVE_ONLY_NO_ORDER`, no expone credenciales ni presume equivalencia entre contratos/proveedores. Fuente desconocida se perfila/diagnostica; solo entra a snapshots/replay canónicos tras criterios de compatibilidad trazables.
- **Estado de código:** pendiente. `diario.verify_account()` compara login/servidor y falla si difieren; no ofrece todavía esta adaptación. No se cambió código ni se ejecutaron pruebas.
- **Aceptación futura:** pruebas por cambio de computadora/terminal, cuenta DEMO, servidor/broker, alias/especificaciones, reloj/DST y proveedor aprobado; confirmar continuidad válida, reporte parcial por símbolo cuando aplique, aislamiento de históricos, idempotencia y rechazo seguro de REAL.
- **Siguiente paso:** diseñar el esquema de perfil adaptativo y su algoritmo de compatibilidad antes de modificar el flujo MT5; definir cómo seleccionar otra configuración DEMO local sin registrar secretos.

## 2026-12-11 10:06 Ecuador — Descarga automática ante datos faltantes

- **Decisión del usuario:** la adaptación debe ser completa en el sentido operativo; si faltan datos requeridos, ICT 3.0 los descarga automáticamente sin pedir autorización en cada ejecución.
- **Política añadida al plan:** obtener datos desde la fuente ya aprobada/asignada para el instrumento (MT5 para 31; Dukascopy solo Brent/WTI), dentro del rango/TF configurado; crear ruta/versionado y recibo/hash, validar cobertura, reloj, orden, duplicados, huecos y vela cerrada antes de incorporar; reintentos idempotentes.
- **Continuidad:** diferencias localizadas se marcan `PARTIAL/UNAVAILABLE` y no detienen instrumentos con datos válidos. Si el proveedor asignado no tiene el tramo, mantener el faltante visible; sin fabricación, sobrescritura, mezcla de históricos, fallback a fuente no aprobada ni cambio silencioso de proveedor.
- **Estado de implementación:** pendiente. Este turno actualizó documentación; no inició descargas ni modificó código/configuración/tareas/datasets. La automatización requiere disponibilidad de la cuenta DEMO y conectividad del proveedor.
- **Seguridad y aceptación:** cuentas REAL siguen rechazadas y modo observe-only se conserva. Aceptación futura incluye prueba sin confirmación repetida, recibo/hash, reanudación idempotente, límites de rango/temporalidad y fallos parciales.

## 2026-12-11 — Provisionamiento ICT2 y contador M2
- Coordinación previa con el release lead M3–6: confirmó que no haría provisión ni despliegue concurrente sobre el runtime; ownership del pin y de las diez sesiones queda en M2.
- Se instaló en el runtime canónico, commit 6dd8c7f578047171454886a149c88bf89b539202, el checkout sparse real de upstream ICT2 en motor_smc/fuentes/ict2. Origin https://github.com/vjack666/ict2.0.git, detached en f453bf2a9d35997cec774048a7ead25237399ac9; HEAD y .git/HEAD verificados, árbol limpio, sparse engine/detectors/tools. El runtime siguió en el mismo commit y Git solo muestra el cache Dukascopy previo.
- Verificación real desde el Python de las tareas y cwd runtime: ict.ROOT/ict.SOURCE apuntaron al checkout canónico; ict.engine() cargó cinco componentes; guard MetaTrader5.initialize = cero llamadas. Sin captura manual/forzada, publicación, órdenes, credenciales exportadas, cambio de cuenta, tareas o reloj.
- Primer intento de staging desde la copia local falló por objeto Git LFS ausente y ajeno al motor (data/raw/EURUSD/EURUSD_M1.parquet); producción no se tocó en ese intento. Se usó luego clon sparse directo del upstream y se verificó antes del movimiento.
- Contador de aceptación M2: 0/10. Las ventanas fallidas del 11-dic no cuentan. Primer corte elegible lunes 14-dic: Londres captura/lectura 02:20/02:40 Ecuador; NY 07:16/07:30. Cada sesión suma solo con captura programada, cobertura aprobada completa, manifest/hash exacto verificado remoto y lectura programada exitosa. Ventana objetivo 14–18 dic si las diez pasan; sin evidencia manual/parcial/replay.
- Rollback definido en C:\Users\v_jac\.codex\worktrees\ict3-m2-preflight-20261211\ICT2_PIN_PREFLIGHT_CANDIDATE.md: mover únicamente el subdirectorio exacto de vuelta al staging si destino, staging, .git real, upstream, pin Git y .git/HEAD, y árbol limpio se verifican. No ejecutado.
- Servicio local 8766 no escuchaba y /api/health rechazó conexión; dos procesos run_ict3_supervisor.py presentes, pero no se atribuyó salud de worker. Release lead informado. Las cuatro tareas M2 están Ready; periodo previo a la captura de Londres del lunes (antes de 02:20 Ecuador) está libre de ellas, condicionado al health gate propio de M3–6.
- Nota de limpieza: el clon staging incompleto `C:\Users\v_jac\.codex\worktrees\ict3-m2-pin-stage-20261211\ict2` permanece aislado; la herramienta rechazó su eliminación recursiva por política, así que se dejó intacto. El runtime no lo referencia.

## 2026-12-11 — Revisión del gate UTC en candidato M3–6
- Revisión read-only de branch codex/ict3-06-07-20261211 en worktree aislado, base 6dd8c7f; branch con cambios locales concurrentes. No se modificó ese candidato ni se ejecutaron pruebas o capturas.
- Gate actual en tools/london/session_certification.py: exige engine_cutoff = cutoff + broker_clock_offset_seconds, muestras LIVE max_last_tick_time, clock_interpretation=compensate y offsets iguales entre freshness/quality/manifest; provenance MT5 también infiere medición del tick clock.
- Incompatibilidades raw UTC en la misma branch: run_daily.py todavía llama freshness con compensate para LIVE y reporta timestamp_semantics legacy en provider_report/capture; collect_opening resta offset a row.time; export_london maneja engine_cutoff global compensado aunque ya asigna offset 0 por símbolo a capturas UTC. Cambiar solo session_certification no basta.
- Contrato comunicado al release lead: propagar evidencia API MT5 UTC_VERIFIED/UTC y source revision; usar epochs raw y cutoff UTC en freshness/opening/export; separar provenance de timestamps de reloj de captura, manteniendo capture window, D1/H4/H1/M15 cerradas y frescas, 33/33 y 132/132, hashes y estado observe-only. No otorgar crédito live por fixtures ni por etiqueta.
- MetaQuotes Python rate API documenta los datos de barras recibidos en UTC: https://www.mql5.com/en/docs/python_metatrader5/mt5copyratesfrom_py. Tests recomendados: mantener checks de reloj si se conservan aparte; fixture LIVE raw UTC sin offset aplicado; aceptación con provenance válida y rechazos sin/con provenance contradictoria, bars stale/future/open, opening M15 no desplazado; partial/recovery siguen sin promoción.
- M2 no se modificó ni corrió fuera de sus ventanas.

## 2026-12-11 — Verificación del contrato UTC M6 en candidato
- Revisión read-only posterior de codex/ict3-06-07-20261211 confirma el cambio ya aplicado por el release lead: LIVE usa interpretación raw; captura/provider report declaran API, revisión y UTC_VERIFIED; collect_opening conserva epochs sin compensar; exportador fija cutoff/offset canónico UTC cuando todos los registros están en UTC.
- session_certification usa _utc_capture_ok para exigir procedencia de ambos proveedores y _tick_corroboration_ok separado para validar tiempo de captura. Se mantienen controles de freshness/corte, apertura cerrada, ventana LIVE, cobertura, hashes y no promoción parcial/recovery. El nombre del check agregador conserva broker_clock, pero su lógica no aplica offset a rates.
- El reporte del worktree indica 345 pruebas aprobadas y no da crédito live. Esta revisión no ejecutó pruebas, capturas ni publicaciones; no se escribieron cambios en el worktree M3–6 ni en runtime M2. Release lead informado; M2 mantiene ownership 10/10.

## M2 — checkpoint de preflight y seguimiento (2026-12-11 17:15 UTC)
- Registros autoritativos: cuatro ejecuciones programadas del viernes 11 (captura y lectura London/NY) fallaron con exit 2; las capturas devolvieron `CAPTURE_FAILED` por falta del pin ICT2 y las lecturas `CANONICAL_BLOCKED`. No cuentan. Los latest remotos siguen en London 2026-12-09 y NY 2026-12-01.
- Revalidación con el ejecutable Python y cwd exactos de las tareas: `ict.engine()` cargó 5 componentes desde el checkout sparse ICT2 con `REVISION=f453bf2a9d35997cec774048a7ead25237399ac9`; `MetaTrader5.initialize` quedó bloqueado y no se llamó. Sin captura, publicación, credenciales, órdenes ni cambio runtime en este checkpoint.
- Las cuatro tareas de sesión siguen `Ready`. Próxima ventana elegible: lunes 14-dic Ecuador, Londres 02:20/02:40 y Nueva York 07:16/07:30. Aceptación acumulada: 0/10; cada sesión requiere captura programada, 33/33 instrumentos y 132/132 instrumento-temporalidad, manifiesto/hash remoto exacto y lectura programada exitosa.
- Creado seguimiento de este chat, días hábiles 07:50 America/Guayaquil, automation id `90cc046c-7c91-433a-9f94-bf45b6a67509`; sin modificar las tareas de Windows. Continúa hasta 10/10 y no fuerza ejecuciones.

## M2 — preflight Dukascopy domingo/lunes (2026-12-11 17:40 UTC)
- En el runtime 6dd8c7f, `tools/london/dukascopy_session.py:capture_series()` pide ayer y hoy para cada símbolo Dukascopy. Un lunes solicita el domingo tanto para UKOUSD como para USOUSD; `fetch_day()` aborta si no encuentra archivo y `parse_raw()` rechaza M15 de cero bytes. Horario oficial Dukascopy: Brent solo lunes-viernes, invierno 01:00 UTC; LIGHT/WTI reabre domingo 23:00 UTC. Horario publicado: https://www.dukascopy.com/swiss/english/cfd/range-of-markets/.
- El archivo local fechado 2026-12-06/07 es `PARTIAL` y solo contextual: Brent no tiene filas domingo y comienza a moverse el lunes a 01:00 UTC tras filas planas previas; WTI contiene fila de reapertura domingo 23:00, pero OHLC plano anterior no acredita actividad y el archivo no tiene volume. Esto no verifica la alimentación del 14-dic.
- Candidato aislado `C:\Users\v_jac\.codex\worktrees\ict3-m2-duka-sunday-20261211\SMC3.0`, rama `codex/m2-dukascopy-session-hours-20261211`, commit `c029d42b4e85ffeb22d07d58a962d8a627d57f94`. Omite la consulta imposible de Brent domingo con prueba basada en horario publicado; exige el M15 de reapertura WTI domingo y Brent lunes; conserva el M15 final exacto y su prueba `finalized`.
- Verificación: 45 pruebas offline en `test_dukascopy_session.py`, `test_failure_modes.py`, `test_session_certification.py`; `git diff --check` limpio. No MT5, feed live, captura, publicación, tarea, cuenta ni runtime modificados. Runtime permanece 6dd8c7f; tareas listas para lunes 14, contador live 0/10.
- Se pidió coordinación al lead M3–6 antes de cualquier promoción. Aún falta captura programada y archivo raw dated 13/14-dic para verificar aperturas/frescura; el test histórico no cuenta como live. Rollback del candidato: revertir el commit; si más tarde se promueve, restaurar únicamente `dukascopy_session.py` al blob de 6dd8c7f, mantener aparte el pin ICT2 y repetir preflight seguro.

## M2 — promoción reversible del guard de horario Dukascopy (2026-12-11 17:46 UTC)
- Coordinación: el lead M3–6 confirmó que no modificó `dukascopy_session.py`, no prepara su promoción desde ese objetivo y no tocará runtime/tareas mientras M2 coordina. En la ventana fuera de ejecuciones, los cuatro jobs de sesión estaban `Ready`; no había dispatcher/captura/publicador activo.
- Promovido únicamente `tools/london/dukascopy_session.py` desde el candidato `c029d42b4e85ffeb22d07d58a962d8a627d57f94`, en runtime base `6dd8c7f578047171454886a149c88bf89b539202`. SHA-256 previo/backup: `d0215801d7096af67f89f740f15da983c3b7b25b323fca9da74195f373b313b1`; nuevo runtime igual al candidato: `d9f91facc58797d5db688695f0ccd2d8b7382c03b5f7c6dfc37acdd1f2cf853f`.
- Copia de reversión verificada: `C:\Users\v_jac\.codex\worktrees\ict3-m2-duka-sunday-20261211\rollback\dukascopy_session.py.6dd8c7f.before`; SHA coincide con el original. Rollback: restaurar solo ese archivo y comprobar de nuevo el SHA original, sin quitar el pin ICT2.
- Preflight posterior con el Python y cwd exactos del scheduler: `ict.engine()` cargó cinco componentes con el pin `f453bf2a9d35997cec774048a7ead25237399ac9`; `MetaTrader5.initialize` estuvo bloqueado y no se llamó. Horario calculado: Brent lunes 01:00 UTC, WTI domingo 23:00 UTC, Brent domingo cerrado. `git diff --check` limpio. No captura, conexión MT5, feed live, credenciales, publicación ni órdenes.
- Las tareas siguen `Ready`; siguiente fecha lunes 14-dic: Londres 02:20/02:40 y NY 07:16/07:30 Ecuador. Conteo live permanece 0/10. El archivo real del 13/14-dic y el M15 final exacto/finalized aún deben observarse en la captura programada; no se acredita el test histórico ni la prueba offline.
- Informe candidato y rollback: `.codex/worktrees/ict3-m2-duka-sunday-20261211/SMC3.0/docs/ict3/M2_DUKASCOPY_MONDAY_WINDOW_PREFLIGHT_20261211.md`. Seguimiento M2 actualizado para revisar raw oil hashes, aperturas M15 y el cierre final exacto.
- Verificación adicional posterior: el intérprete/cwd programado importó `session_dispatch.py → run_daily.py → dukascopy_session.py` directamente del runtime canónico; `run_daily.duka` y `dukascopy_session` fueron el mismo módulo desplegado. MT5.initialize quedó bloqueado/no se llamó; no se ejecutó ninguna función de captura. El seguimiento automático `90cc046c-7c91-433a-9f94-bf45b6a67509` quedó ampliado para revisar raw oil hashes, aperturas WTI domingo/Brent lunes, y el M15 exacto final con `finalized`.

- Gate de fin de semana verificado sin ejecutarlo: ICT3_Weekend_Reconcile sigue Ready en modo WeeklyCycle, próximo viernes 15:00; ict3_windows_startup_gate.ps1 devuelve WeekendOff si no hay listener. Puerto 8766 no escuchaba al revisar; no se ejecutó override ni se cambió la tarea.


## M2 — corrección reversible de archive-root (2026-12-11 13:06 Ecuador)
- Tras la ventana real del viernes, se verificaron las cuatro tareas Londres/NY (capture/read) en Ready, sin ejecución activa. Las cuatro acciones contenían --archive-root hacia ict3_history_2y_2024-12-09_2026-12-09, ruta inexistente; al fallar la captura remota del viernes, los lectores siguen bloqueados. GitHub conserva London latest 2026-12-09 y NY latest 2026-12-01. Conteo elegible sigue 0/10.
- El archivo existente datasets/ict3_history_2y_2024-12-11_2026-12-11 fue leído con el Python de las tareas y el lector dukascopy_session.py del runtime; se validaron por SHA 25 chunks en cada una de 8 series UKOUSD/USOUSD x D1/H4/H1/M15. SHA del manifest 69c8019b8c3474f9546cea97ef7273487067ed53862cda344ac818e232f4b0dc. No se descargó ni capturó.
- Actualizado únicamente el argumento --archive-root de las cuatro tareas de sesión habilitadas; se conservaron horarios/fases/executable/cwd/account config/productor/publicador/lector/destino. NextRun 14-dic: Londres 02:20/02:40 y NY 07:16/07:30 Ecuador. Runtime source sigue en HEAD 6dd8c7f; ict.engine() cargó los cinco módulos del detached pin f453bf2a9d35997cec774048a7ead25237399ac9 desde el entorno/cwd exactos de tarea, con MetaTrader5.initialize bloqueado y nunca invocado.
- Respaldo XML de las cuatro definiciones y acciones anteriores: C:\Users\v_jac\.codex\worktrees\ict3-m2-duka-sunday-20261211\rollback\task-archive-root-20261211-1305-0500; rollback exacto de solo acciones: rollback.ps1; registro del cambio: applied.json. No se tocaron tareas 08:30 deshabilitadas, runtime code, cuenta, reloj, órdenes o publicaciones. Sigue pendiente la evidencia live programada y el aceite raw fechado 13/14-dic; 0/10.


## M2 — disponibilidad del seguimiento automático (2026-12-11 13:11 Ecuador)
- La consulta privada del automation ID previamente anotado respondió que no está disponible en el contexto actual; el listado actual de 12 tareas no contiene un seguimiento M2. No se concluye que haya sido eliminado globalmente. No se crea un monitor duplicado. El objetivo continúa activo en este chat; verificar el log local y GitHub después de cada corrida programada. Esto no cambia el conteo 0/10 ni los horarios Windows.


## M2 — aceptación offline del pipeline runtime (2026-12-11 13:13 Ecuador)
- En el checkout runtime 6dd8c7f, con el mismo Python que usan las tareas y sin capturar/publicar, corrí cinco suites dirigidas: test_dukascopy_session.py, test_failure_modes.py, test_session_certification.py, test_idempotency.py y test_real_exporter_limits.py → 51 passed.
- Cobertura revisada: carga de archivo y hashes, frescura/fallos cerrados, lector que rechaza punteros viejos/inconsistentes, no promover partial/recovery, retry exacto del paquete, artefactos deterministas/idempotentes y push fallido recuperable sin reemplazar HEAD/índice.
- Esta evidencia verifica software aislado por tests; no demuestra feeds vivos ni publicación programada. London/NY del viernes continúan excluidos, latest remotos siguen 2026-12-09 / 2026-12-01 y el conteo M2 permanece 0/10.


## M2 — preflight de argumentos de tareas (2026-12-11 13:16 Ecuador)
- Los cuatro argumentos exactos guardados en Programador se pasaron al parser real de session_dispatch.main con el Python y cwd programados; solo se sustituyó dispatch() por un stub que devuelve PREFLIGHT_ONLY y no escribe log.
- Las cuatro rutas produjeron sesión/fase correctas y propagaron ICT3_DUKASCOPY_ARCHIVE al directorio existente 2024-12-11_2026-12-11; no se ejecutó capture/read real, MT5, red o cuenta. Se añadió a la suite de preflight, no al conteo M2.


## M2 — precondición remota del publicador (2026-12-11 13:18 Ecuador)
- En modo solo lectura, git ls-remote HTTPS del repo configurado vjack666/SMC3.0 devolvió main = 6dd8c7f578047171454886a149c88bf89b539202, igual al HEAD del cwd que usan las tareas.
- publish_london.push_paths() exige esa igualdad antes de publicar y limita paths al bundle pedido; solo crea el commit y mueve HEAD tras push aceptado, verificando remote_head si hay error de transporte. La autenticación de escritura y publicación real no se han probado y se dejan al próximo job autorizado; no se intentó push ni se activó GitHub Actions.


- Continuación de preflight publish (13:19 Ecuador): git author/committer identities y credential.helper=manager están configurados en el usuario del runtime. No se leyó ni exportó credencial; esto no demuestra que el helper pueda escribir en GitHub bajo el contexto no interactivo de la tarea. Verificar solo con el push normal de la próxima captura programada.


## 2026-12-11 13:22 Ecuador — matriz de cierre del objetivo M2 original

| Requisito | Estado actual | Evidencia y límite |
|---|---|---|
| Reconciliar PR #3 con revisión local | Código integrado | PR #3 está cerrado/fusionado; merge commit 105f2c985a57316bc3622e8ccf3480c65f1c6980; Actions run 13 success en HEAD a2745bf según el registro del PR. Esto prueba integración/CI, no operación. |
| Dukascopy en ambos cortes | Implementado; live pendiente | Routing compartido deja 31 símbolos MT5 y UKOUSD/USOUSD por Dukascopy. Runtime comparte session_dispatch para London/NY. La sesión del viernes falló antes de una captura de feed válida; no hay canario live exitoso. |
| London y NY 33/33, 132/132 | Pendiente live | El gate y los tests offline cubren catálogo/perfil completo. Último remoto London 2026-12-09: 31/33 y 190 archivos; NY 2026-12-01: 202 archivos. No usar diagnósticos o fixtures como certificación live. |
| Frescura, cierres y hashes | Verificado en software; live pendiente | 51 pruebas dirigidas pasaron en runtime para Duka, fallas, certificación, idempotencia y publicación. La evidencia de una sesión real requiere archivos frescos/cerrados y hashes remotos cotejados. |
| Recuperación MT5/Dukascopy/GitHub | Verificado offline solamente | Tests comprueban fallo cerrado, retry/push fallido y preservación de HEAD/índice; no se observó una caída real de proveedor durante una ventana programada. |
| Idempotencia y sin publisher duplicado | Verificado offline/inventario actual | Tests del escritor y retry pasaron. Inventario Windows encontró cuatro tareas 0815 activas (capture/read por London/NY) y dos tareas London 0830 deshabilitadas; sin duplicado activo del dispatcher en la búsqueda. |
| GPT rechaza snapshots antiguos/no certificados | Verificado | Tests de latest viejo/contrato inválido pasan; lectores programados del viernes devolvieron CANONICAL_BLOCKED y no avanzaron GPT porque no había nueva publicación canónica. |
| Publicación remota y lectura efectiva ambas sesiones | Pendiente | GitHub latest sigue London 09-dic y NY 01-dic; el push real y reader PASS de una nueva sesión no se han observado. |
| Recurrencia autónoma 10/10 | Pendiente, 0/10 | Las dos capturas del viernes fallaron antes del pin ICT2 y no cuentan. Primeras sesiones elegibles: lunes 14-dic en horarios Windows ya verificados. |

Estado del objetivo: PARTIAL, no completo. Cierre requiere cinco días hábiles consecutivos con las diez sesiones completas y cada sesión capturada por tarea, con cobertura 33/33 + 132/132, manifest/hash remoto exacto y lectura programada positiva. No se concede crédito manual, parcial, replay ni retroactivo.


## M2 — preflight de rutas de configuración (2026-12-11 13:24 Ecuador)
- Para las cuatro tareas activas 0815, el account-config path existe y es legible como archivo, y el archive-root corregido existe. Se comprobó apertura/cierre del descriptor sin leer contenido ni exportar credenciales.
- Horarios continúan lunes 14-dic 02:20/02:40 Londres y 07:16/07:30 NY Ecuador; jobs Ready. No se ejecutó MT5 ni captura.

## 2026-12-11 13:34 Ecuador — Revalidación M2 posterior a la provisión ICT2

- **Estado:** `PARTIAL / NO CERTIFICADO`; conteo de recurrencia 0/10. No hubo captura, lectura ni ejecución manual durante esta comprobación.
- **Runtime y engine:** runtime `C:\Users\v_jac\.codex\worktrees\ict3-session-runtime\SMC3.0`, HEAD `6dd8c7f578047171454886a149c88bf89b539202`; el único cambio de fuente allí sigue siendo `tools/london/dukascopy_session.py` con SHA-256 `d9f91facc58797d5db688695f0ccd2d8b7382c03b5f7c6dfc37acdd1f2cf853f`. ICT2 es un checkout Git real en `motor_smc/fuentes/ict2`, HEAD `f453bf2a9d35997cec774048a7ead25237399ac9`. En el Python y CWD de Scheduler, `export_london.load_engine(runtime)` devolvió el motor, revisión ICT2 correcta y catálogo 33; `MetaTrader5.initialize` se reemplazó por una guarda que falla y no se invocó.
- **Tareas:** las cuatro tareas 08:15 (capture/read Londres y NY) están habilitadas y `Ready`, RunAs interactivo `v_jac`; próxima ventana lunes 2026-12-14: Londres 02:20/02:40 y NY 07:16/07:30 Ecuador. Sus acciones usan el dispatcher/runtime, Python de la venv principal, config externa existente (ruta verificada sin leer su contenido) y archivo histórico existente. El manifest de ese archivo conserva SHA-256 `69c8019b8c3474f9546cea97ef7273487067ed53862cda344ac818e232f4b0dc`. No se cambiaron tareas ni configuración en esta revisión. Equipo conectado a corriente con suspensión AC = nunca; la sesión `v_jac` figura activa.
- **Viernes 11-dic:** los cuatro logs de Scheduler muestran Londres capture/read y NY capture/read con `CAPTURE_FAILED` / `CANONICAL_BLOCKED`, exit code 2, por falta del pin; esas sesiones no cuentan y no se otorga crédito retroactivo.
- **GitHub main, lectura actual:** Londres `latest.json` sigue en 2026-12-09 (`VALIDATED`, 190 archivos, cutoff 03:15 Ecuador); Nueva York sigue en 2026-12-01 (`VALIDATED`, 202 archivos). No hay prueba de publicación/lectura positiva para el 11-dic ni avance remoto reciente.
- **Riesgos separados:** el pin ICT2 ya pasa el preflight real de carga; falta demostrar que captura y lector programados completen el ciclo. La salud local 8766 continúa sin comprobar/indisponible según auditoría anterior, pero las tareas de snapshot usan el engine directamente; no se atribuye a ello el fallo anterior. El riesgo de apertura/finalización Dukascopy de Brent/WTI para el lunes aún requiere feed fechado; no relajar vela final ni intercambiar proveedores.
- **Próximo paso:** observar las cuatro tareas del lunes sin forzarlas. Cada sesión solo suma si la captura LIVE está en ventana, tiene 33/33 y 132/132, freshness/velas cerradas y hashes válidos, se verifica el manifest/hash exacto en remoto y su lector programado certifica. Objetivo 10/10 permanece activo.
## 2026-12-11 13:36 Ecuador — Coordinación de integración M2 + UTC raw

- **Hallazgo de compatibilidad:** el runtime actual en `6dd8c7f` aún llama `freshness.build_report(... interpretation="compensate")` y desplaza `engine_cutoff` por `broker_clock_offset`. La referencia oficial de MetaQuotes para `copy_rates_from_pos` especifica que el tiempo de barras recibido por la API está en UTC: https://www.mql5.com/en/docs/python_metatrader5/mt5copyratesfrompos_py. El candidato M3–M6 ya implementa timestamps UTC raw, offset cero y `capture_clock_utc`; aún no está desplegado. No se alteró el runtime.
- **Corrección Dukascopy transferida para revisión, sin sobrescribir el worktree M3–M6:** commit candidato `c029d42b4e85ffeb22d07d58a962d8a627d57f94`, test específico `test_dukascopy_session.py`: 12 passed; SHA del archivo aplicado `d9f91facc58797d5db688695f0ccd2d8b7382c03b5f7c6dfc37acdd1f2cf853f`. Rollback del archivo base `6dd8c7f` archivado con SHA-256 `d0215801d7096af67f89f740f15da983c3b7b25b323fca9da74195f373b313b1`.
- **Coordinación:** lead M3–M6 confirma que ensamblará una única revisión candidata combinada con contrato UTC y fix Dukas; volverá a correr el conjunto completo. No se tocarán acciones/tareas ni runtime hasta comprobar el hash/diff, pin ICT2, archive-root, ausencia de procesos activos, health/revision/worker/feed y rollback, y acordar una ventana segura.
- **Estado M2:** `PARTIAL / NO CERTIFICADO`, 0/10. El pin real carga; las últimas ejecuciones válidas remotas siguen ausentes. Si la candidata única no está aprobada y desplegada con tiempo para el lunes, no forzar captura ni adjudicar crédito; observar resultados reales tal como ocurran y aplicar el candidato en la siguiente ventana segura.
## 2026-12-11 13:48 Ecuador — Revisión de candidata combinada y gate de salud

- **Candidata M3–M6:** el worktree coordinado ahora incorpora `tools/london/dukascopy_session.py` y sus tests con el mismo contenido que el fix M2 (SHA-256 `d9f91facc58797d5db688695f0ccd2d8b7382c03b5f7c6dfc37acdd1f2cf853f`; Git blob `bda5ea78479dedfef8bd4ee3a2f120e8b6ac49c0`). El lead reportó suite completa combinada `349 passed, 1 warning Pandas4`; se conserva como evidencia reportada por el lead, no operación live. M2 no modificó el worktree coordinado.
- **Runtime:** el fix de horas Dukascopy ya está aplicado al runtime desde la coordinación posterior a las ventanas del viernes; conserva rollback byte-copy del archivo base (`d0215801d7096af67f89f74015da983c3b7b25b323fca9da74195f373b313b1`). La revisión confirma SHA activo `d9f91f...`; ICT2 pin f453bf2 continúa cargando. Esta comprobación no escribió runtime.
- **Gate para promoción única:** a las 13:48 Ecuador no hay listener en 8766 y `GET /api/health` rechaza la conexión. No se inició el servicio. El gate coordinado exige health/revisión/worker/feed, observe-only y rollback antes de un despliegue; por ahora no pasa. Sin corridas M2 activas; las cuatro tareas 0815 siguen `Ready/Enabled` para lunes 14-dic.
- **Remoto/recurrencia:** latest sigue Londres 9-dic, 190 archivos; NY 1-dic, 202 archivos. El viernes fallido no cuenta: M2 permanece `PARTIAL`, 0/10.
- **Siguiente paso:** esperar la revisión final del candidato exacto y una ventana normal segura; comprobar health sin forzar captura/lectura ni activar override. Si el gate no se resuelve antes, dejar que las sesiones programadas ocurran con el runtime vigente y evaluarlas por evidencia real; nunca fabricar crédito.
## 2026-12-11 13:50 Ecuador — Causa de health 8766 en CIRCUIT_OPEN

- **Diagnóstico read-only:** `runtime/ict3-server-lifecycle/status.json` muestra `state=CIRCUIT_OPEN`, `mode=OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`, `worker_pid=null`, supervisor PID 3220. El proceso `pythonw.exe` del supervisor sigue presente; no hay listener en 8766 ni respuesta `/api/health`.
- **Causalidad observable:** `supervisor.log` anota el 11-dic 08:57 Ecuador `worker_health_failed`, luego tres `recovery_attempt_failed` y apertura del circuito. La última respuesta guardada de health era `DEGRADED`: motor LIVE, catálogo 33, pero `mt5_connected=false`, `MT5ConnectionError`. El issue codificado por supervisor fue `HEALTH_IDENTITY_MISMATCH`; la respuesta previa apunta a MT5 no disponible como causa de pérdida de salud. No se leyó/exportó credencial alguna.
- **Acción:** se notificó al lead M3–M6. No se inició supervisor/worker, no se forzó conexión a MT5 y no se desplegó. El gate de health/feed no pasa; candidato en pausa hasta operación normal segura y revisión coordinada.
- **Impacto M2:** las tareas M2 disparan el engine directamente; su próximo corte es lunes 14-dic. Este problema de service health no cambia el resultado de los logs del viernes ni da crédito. M2 sigue PARTIAL, 0/10.
## 2026-12-11 13:53 Ecuador — Corrección de zona horaria y feed MT5 puntual

- **Corrección de auditoría:** el evento `worker_health_failed` guardado como `at_utc=2026-12-11T08:57:15Z` ocurrió a las **03:57:15 Ecuador (UTC−5)**. El texto de la sección 13:50 que lo llamó 08:57 Ecuador reflejó la conversión local de PowerShell, no el campo UTC; esta nota corrige la hora.
- **Feed read-only actual:** terminal MT5 ya abierta, en el Python/CWD exactos de Scheduler: `initialize=True`, terminal conectada, identidad DEMO `MetaQuotes-Demo`, ticks presentes para **31/31 rutas MetaTrader5** con los aliases explícitos de los tres índices. No se consultó login/balance, no se leyeron velas OHLC, no se cambió cuenta; `mt5.shutdown()` al terminar. Los dos instrumentos petroleros pertenecen a Dukascopy, no entran en este conteo.
- **Límite:** esto es solo conectividad/ticks en un instante fuera de ventana; no demuestra frescura M15, velas finalizadas al corte, captura LIVE ni publicación. La primera comprobación directa 28/33 mezclaba los dos símbolos Dukas y tres índices sin resolver; el conteo correcto del proveedor MT5 aplica `resolve_session_mt5_symbol` y da 31/31.
- **Health M1:** sigue `CIRCUIT_OPEN`, worker nulo, supervisor presente, sin listener y `/api/health` rechazando. El feed ya conectado ahora no revierte por sí mismo el estado del supervisor. Se mantiene sin restart/despliegue hasta nueva coordinación y ventana normal segura.
- **M2:** tareas 0815 aún listas para lunes 14-dic; conteo sigue 0/10 y Friday sin crédito.

## 2026-12-11 14:05 Ecuador — Estado del objetivo M2 tras fallas del viernes

- **Estado:** PARTIAL / NO CERTIFICADO; recurrencia elegible 0/10. Se verificaron las cuatro tareas capture/read habilitadas y en Ready; próxima ventana lunes 14-dic: Londres 02:20/02:40 y Nueva York 07:16/07:30 Ecuador. Las cuatro últimas ejecuciones del viernes terminaron con código 2; captura no válida y lectura bloqueada. No se otorga crédito retroactivo.
- **Archivo histórico:** las cuatro acciones ya contienen --archive-root hacia datasets/ict3_history_2y_2024-12-11_2026-12-11; ruta existe y manifiesto SHA-256 69c8019b8c3474f9546cea97ef7273487067ed53862cda344ac818e232f4b0dc coincide. Esta revisión solo leyó las acciones y el manifiesto; no modificó tareas.
- **Health del servicio M1:** status.json conserva CIRCUIT_OPEN, worker_pid=null, worker_instance_id=null, entry_authorized=false; el último health reportado tiene DEGRADED, mt5_connected=false y MT5ConnectionError. No se reinició ni desplegó servicio. El feed 31/31 MT5 fue una lectura puntual previa, no certifica esta health, frescura ni velas cerradas.
- **Siguiente paso seguro:** mantener el despliegue coordinado detenido hasta que el owner confirme ventana y health/worker/revisión/feed/observe-only pasen; no correr a mano. Después, evaluar la sesión programada del lunes con manifiesto/hash remoto exacto y lectura automática. El objetivo de cinco días hábiles no puede cerrarse antes de 10/10 sesiones completas.


## 2026-12-11 14:08 Ecuador — Coordinación confirma gate cerrado

- El lead M3–M6 volvió a comprobar a las 14:07 Ecuador: servicio en CIRCUIT_OPEN, worker null, sin listener 8766. El preflight MT5 31/31 no restaura el health. Confirma que no hay ventana segura de despliegue antes del lunes mientras falle ese gate.
- Se mantiene ownership M2 de las tareas y las 10 sesiones. Si la captura del lunes está activa, no competir con ella; despliegue solo en ventana coordinada con health/worker/revisión/feed/observe-only PASS. Sin reinicio, despliegue ni cambios a tareas/runtime en esta revisión.


## 2026-12-11 14:10 Ecuador — Preflight real del pin ICT2 por ruta Scheduler

- Con el ejecutable declarado en la tarea Windows y su working directory exacto, se importó tools.london.export_london.load_engine(runtime) y se ejecutó ict.engine(). Resultado: PASS; cinco módulos cargados desde el checkout Git real motor_smc/fuentes/ict2, HEAD f453bf2a9d35997cec774048a7ead25237399ac9. Perfil reportado D1/H4/H1/M15.
- El código de ict.engine() valida .git/HEAD y no llama a MT5; no se inicializó MT5, no hubo captura, lectura de OHLC, publicación, orden ni crédito live. El error de pin que causó el fallo del viernes queda resuelto para el preflight local actual, sujeto a la corrida programada real.
- Health M1 permanece CIRCUIT_OPEN/worker null. No se desplegó ni cambió el runtime/tarea; próxima ventana real lunes 14-dic. M2 sigue 0/10 hasta captura/lectura programada completa y prueba remota exacta.


## 2026-12-11 14:14 Ecuador — Auditoría de espera M2

- No hubo ejecución nueva desde el viernes. Las cuatro tareas siguen Ready para el lunes 14-dic (Londres 02:20/02:40; Nueva York 07:16/07:30 Ecuador); las últimas ejecuciones viernes quedaron en exit 2. Conteo elegible continúa 0/10.
- Lectura directa de los punteros de main confirma Londres 2026-12-09 (190 archivos) y Nueva York 2026-12-01 (202 archivos); no hay prueba remota de un corte nuevo ni lectura exitosa.
- El supervisor conserva CIRCUIT_OPEN, worker nulo, entry_authorized=false y sin listener 8766. Se mantiene el despliegue en espera; no se fuerza una corrida, ni se cambian runtime/tareas. Sin un cambio externo (health coordinado o próximas ejecuciones reales), no hay otra comprobación segura que aumente cobertura.

## 2026-12-11 14:53 Ecuador — M1: recuperación acotada preparada; espera del corte semanal

- **Estado:** `PARTIAL` (código `IMPLEMENTED`; suite aislada `VERIFIED`; operación real aún no certificada). No declarar M1 al 100%.
- **Cambios en checkout:** circuito persistente fail-closed, marcador durable `circuit-state.json`, acción de recuperación única con intento consumido antes de actuar y liberación solo tras health completo; `START` del ciclo semanal reusa el gate mientras siga `CIRCUIT_OPEN`. En fallo conserva circuito abierto. Sin órdenes y sin eliminar el estado.
- **Revisión de seguridad:** backup previo `runtime/ict3-server-lifecycle/rollbacks/server_lifecycle-before-circuit-recovery-20261211-1446.py`, SHA-256 `F7F2EA3F251264DEF7B9AFF4C676D46BBD097BE7D731F47D3090512277FE7DAF`. Circuito actual `OPEN`, `recovery_attempted=false`, 3 fallos. No tocar MT5, ACL, tareas ni calendario.
- **Pruebas en checkout principal:** `pytest -q -p no:cacheprovider test_circuit_open_gate.py test_circuit_recovery_once.py test_weekly_recovery_entrypoint.py test_server_lifecycle.py test_supervisor_entry.py` → 51 passed, 2 skipped; `git -c core.whitespace=cr-at-eol diff --check -- ...` → PASS. Pruebas aisladas; no equivalen a recuperación ni a health real.
- **Estado vivo observado a 14:53 Ecuador:** `status.json` `CIRCUIT_OPEN`; worker nulo; supervisor PID 3220 presente con proceso viejo; puerto 8766 sin listener; último health indica MT5 `UNAVAILABLE`/`MT5ConnectionError`, aunque mantiene `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`. La causa raíz de MT5/red no queda demostrada. `ICT3_Weekend_Reconcile` habilitada, siguiente ejecución 15:00 Ecuador, sin cambios.
- **Decisión de ventana:** faltan pocos minutos para el límite de viernes, insuficientes para una recuperación controlada y su validación. No reiniciar ahora; dejar que actúe el ciclo existente. Como ya no había worker antes de las 15:00, cualquier `WEEKEND_OFF` no acredita un cierre real del worker: viernes queda pendiente/no certificable.
- **Siguiente paso concreto:** observar solo el límite de hoy y conservar log/proceso/tarea; el lunes 14-dic, comprobar el disparador real 00:00 Ecuador y que crea una instancia nueva. Si la guarda lo permite, exigir health `HEALTHY`, revisión activa esperada, worker/listener/frontend listos, MT5 conectado, catálogo 33, modo de observación y sin autorización de entrada; un fallo debe dejar el circuito abierto. Luego probar `abrir-smc.cmd` una vez a través de la entrada del usuario, con reutilización/maximizado/sin terminal residual, y entregar health a M3–6 solo con todos los gates. M1 sigue pendiente además de evidencia real de drenaje viernes con worker presente y arranque lunes; no mezclar M2.

### Evidencia del límite semanal viernes — 2026-12-11 15:00 Ecuador

- Lectura a las 15:00:20.551 Ecuador: tarea `ICT3_Weekend_Reconcile` ejecutada a las 15:00:00, resultado 0; próximo trigger lunes 2026-12-14 00:00. `status.json` pasó a `STOPPED`, motivo `WEEKEND_SCHEDULED_SHUTDOWN`; listener 8766 ausente.
- El `supervisor.log` registra `worker_stopped` con `WEEKEND_SCHEDULED_SHUTDOWN` y luego `supervisor_stopped`. Pero las lecturas pre-límite confirmaron worker `null` y puerto cerrado desde antes de las 15:00. Por ello no se acredita detención de un worker activo: criterio de cierre viernes sigue `PARTIAL`.
- `circuit-state.json` permanece `OPEN`, intento de recuperación no consumido. No se hizo restart, override, cambio de calendario/tarea, MT5 ni orden. El lunes debe ser el trigger programado real y producir una instancia nueva saludable; sin catch-up manual.

## 2026-12-11 15:00 Ecuador — Bitácora semanal ICT 3.0

- **Objetivo:** preparar el primer informe semanal de objetivos ICT 3.0 con evidencia del checkout y su registro vigente, preservando las fuentes originales.
- **Estado:** `PARTIAL_WITH_PENDING_VERIFICATIONS`.
- **Informe nuevo:** `docs/ict3/bitacoras_semanales/ICT3_bitacora_2026-12-11.md` (periodo 2026-12-04 15:00 a 2026-12-11 15:00 America/Guayaquil).
- **Hallazgos clave:** M15-only tiene commits y validación aislada; Londres 2026-12-09 cuenta con validación 9/9, 37 invariantes y manifiesto 190 archivos; M1 permanece parcial (51 PASS/2 SKIP, pero circuito abierto y sin worker/listener al corte); M2 continúa 0/10 tras cuatro tareas del viernes con código 2; la tarea semanal de 15:00 terminó 0 pero encontró al worker ya ausente.
- **Fuentes/límites:** `docs/ict3/COLA_TECNICA_CONTINUA.md` no existe en este checkout; se usaron `00_PLAN_TRABAJO_ICT3.md` y esta bitácora. Sin pruebas, MT5, cambios de runtime, commits o publicaciones en esta ejecución. Los registros originales de trabajo, snapshots y reportes no se editaron.
- **Siguiente paso:** verificar el disparo real del lunes 2026-12-14 00:00 Ecuador para M1 y las siguientes capturas/lecturas M2; no otorgar crédito hasta comprobar health, manifest/hash remoto y lectura canónica.

## 2026-12-11 - Read-only graph inventory
- Recorded at: 2026-12-11T17:48:03.965-05:00
- Inspected folders and graph relationships without reading Markdown content.
- Delivered a per-file responsibility summary for active SMC3.0, messaging, and root bridge modules.
- Saved the closure in shared Engram.
- No application source code was changed.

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

## 2026-12-11 18:26 Ecuador — Encaje del radar de pares

- Objetivo: ubicar la propuesta de seguimiento automático dentro del plan maestro vigente.
- Resultado: M3 reúne descubrimiento, radar e interfaz; proximidad porcentual y estocástico informativo son ampliaciones propuestas. M4, M5 y M6 cubren datos, evaluación y release, respectivamente.
- Evidencia: `00_PLAN_TRABAJO_ICT3.md`, secciones M3–M6. Las nueve pruebas del monitor citadas en la conversación usaron datos simulados; no se comprobó MT5 en vivo.
- Siguiente paso: precisar los criterios de proximidad sin convertir la watchlist en filtro previo ni alterar las guardas observe-only y M15 mínimo.

## 2026-12-11 18:34 Ecuador — Plan de automatización del seguimiento

- Objetivo: publicar el plan de un agente que siga escenarios vela a vela con contexto persistente de temporalidades y noticias del sistema.
- Resultado: propuesta `PLAN_AUTOMATIZACION.md`, enlazada desde el Módulo 3 del plan maestro; no se implementó ni activó el agente.
- Restricciones: D1/H4/H1/M15, solo observación, continuidad verificable y datos faltantes explícitos. El descanso semanal existente no se modificó.
- Siguiente paso: definir la convivencia del servicio 24 horas con el descanso semanal y verificar las fuentes reales de noticias antes de diseñar su integración.
