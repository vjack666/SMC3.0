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

## 2026-12-10 09:03 Ecuador — Auditoría M2: integración Dukascopy en pipeline compartido

- **Objetivo:** implementar el proveedor en vivo aprobado de Dukascopy dentro del capturador común de Londres/Nueva York, con procedencia verificable y sin habilitar publicación remota.
- **Estado:** `IMPLEMENTED_PARTIAL`; esta rama aún requiere observación operativa y no satisface el cierre de M2.
- **Cambios:** `tools/london/dukascopy_session.py` combina el archivo histórico ya existente con capturas de Dukascopy, verifica SHA-256/conteos, rechaza conflictos y conserva bytes originales. `run_daily.py` entrega UKOUSD/USOUSD al motor ICT fijado y arma pruebas UTC, velas M15 y frescura. `session_certification.py` exige procedencia del archivo y marcas de tiempo válidas; `export_london.py` aplica el reloj de cada proveedor. Se ajustaron pruebas sintéticas.
- **Evidencia:** compilación Python focalizada correcta; `pytest -q tools/london/tests/test_dukascopy_session.py tools/london/tests/test_session_certification.py tools/london/tests/test_real_exporter_limits.py tools/ny/test_export_newyork.py`: 44/44 PASS. Incluye pruebas de lectura/hash del archivo, conflicto archivo-feed, gates de certificación y conversión horaria mixta.
- **Comprobación interrumpida:** una invocación offline del motor sobre historia completa de dos símbolos/four timeframes fue detenida tras 90 s sin salida; no se declara verificada la compatibilidad de rendimiento del motor con ese volumen. No hubo descarga de datos, conexión a MT5, órdenes ni publicación.
- **Límites/bloqueos:** el trabajo está aislado en `SMC3.0.worktrees/module2-sessions-20261209`, rama `codex/module2-session-pipeline-20261209`; no se integró a `main`. No se verificó captura en ventana real, renovación de 33/33 y 132/132, lectura/publicación remota ni 10/10 sesiones consecutivas. Continúa el bloqueo previamente documentado contra activar GitHub Actions/publicación remota.
- **Siguiente paso:** optimizar o acotar la entrada del motor si el smoke offline confirma lentitud; ejecutar captura controlada en las próximas ventanas de ambas sesiones, auditar bundles y sólo después evaluar las condiciones autorizadas de integración/publicación.

## 2026-12-10 09:20 Ecuador — Verificación real del adaptador y límite nativo del motor

- **Actualización de estado:** se resolvió la lentitud registrada en la auditoría anterior. El motor MT5 nativo entrega `BAR_COUNT + 1` velas (551); la ruta Dukascopy ahora valida el archivo histórico completo y entrega al mismo motor esa misma ventana para D1/H4/H1/M15.
- **Cambios nuevos:** las capturas recientes sustituyen velas parcialmente formadas del corte histórico; se registra SHA-256 del OHLC anterior/nuevo. El lector admite D1 vacío solo para el día UTC actual, y el motor recibe un marcador UTC sin OHLC de precio, que `analyze_bars` enmascara como vela en formación. La certificación limita ese caso al D1 actual, valida los hashes de revisión y verifica la fecha UTC de cada vela sustituida. Las cuatro descargas de timeframe por símbolo corren en paralelo acotado a cuatro.
- **Evidencia offline:** 8/8 llamadas al motor real (dos símbolos × cuatro marcos), cada una con 551 filas de entrada; M15 terminó exactamente en el corte y los otros marcos devolvieron sus cierres causales. Tiempo por análisis: 1,76–2,73 s.
- **Evidencia del proveedor vivo (diagnóstico, no snapshot canónico):** Dukascopy devolvió archivos recientes para UKOUSD y USOUSD en D1/H4/H1/M15; el lector mezcló las ocho series con el histórico local verificado y el motor completó los dos símbolos en 31,4 s. Ambos M15 coincidieron con el corte de prueba. El archivo D1 del día actual vino vacío (0 bytes); el D1 del día previo sí traía una vela. Hubo una revisión de vela archivada en H4 y otra en M15 por símbolo; el proveedor actual fue preferido y ambas huellas quedaron registradas. No se descargó de nuevo el histórico de dos años.
- **Pruebas:** `compileall` pasó; las cuatro suites focalizadas (`test_dukascopy_session.py`, `test_session_certification.py`, `test_real_exporter_limits.py`, `test_export_newyork.py`) pasaron, 48/48 al momento de este registro. Incluyen caso D1 vacío, rechazo de vacío fuera del día actual, actualización explícita de velas archivadas y validación de hashes.
- **Alcance de esta evidencia:** el diagnóstico de feed se ejecutó después de las ventanas canónicas y en un directorio temporal. No certifica cobertura 33/33 y 132/132, nueva lectura del puntero remoto, publicación o recurrencia 10/10. No hubo conexión a MT5, órdenes ni publicación remota; GitHub Actions continúa desactivado.
- **Siguiente paso:** pasar la ventana canónica de Londres y Nueva York con el checkout desplegado, verificar ambos bundles y la lectura efectiva remota cuando la restricción de publicación se resuelva, y acumular 10/10 sesiones en cinco días hábiles.

## 2026-12-10 09:23 Ecuador — Recuperación idempotente y certificación de revisiones

- **Cambios:** cada intento usa un `provider_capture_id` UUID separado, por lo que una recuperación tras fallo puede guardar bytes nuevos sin colisionar con el diagnóstico anterior. Si ya existe el bundle canónico, el runner vuelve a promover sus bytes existentes sin recapturar. La certificación comprueba que cada vela revisada sea UTC-alineada y pertenezca a una de las fechas cuyos archivos vivos se hashearon.
- **Pruebas:** las cuatro suites focalizadas pasan 49/49; se agregó cobertura para reintentar el bundle canónico sin recaptura y para hashes de revisión válidos/inválidos. `git diff --check` pasó.
- **Límite:** no se cambia el estado operativo del módulo; las ventanas reales completas, publicación remota y recurrencia 10/10 siguen pendientes.

## 2026-12-10 09:48 Ecuador — Revalidación offline de M2 y estado de integración

- **Estado:** `IMPLEMENTED_PARTIAL`; Módulo 2 continúa sin certificación operativa.
- **Integración:** el worktree `codex/module2-session-pipeline-20261209` contiene el pipeline `run_session` compartido. `tools/ny/run_daily.py` pasa `newyork_0815` al mismo runner; `provider_routing.py` enruta Brent/WTI a Dukascopy y el lector/proveedor se ejecuta desde `tools/london/run_daily.py` para las sesiones configuradas. La fachada del publicador NY delega el gate compartido.
- **Pruebas vigentes en este checkout:** `pytest -q tools/london/tests tools/ny/test_export_newyork.py` finalizó con código 0; `compileall -q tools/london tools/ny` finalizó con código 0; `git diff --check` no reporta whitespace errors (solo avisos de conversión LF/CRLF). Los tests de NYC verifican calendario IANA, runner/fachada, gate de publicación y fallo seguro; no sustituyen una captura con cuenta/feed reales.
- **Límite operativo:** no ejecuté captura integral desde este worktree porque carece de `data/cuenta.json`; no copié credenciales ni alteré la configuración. Por tanto no hay evidencia nueva de los 33 símbolos, 132 series, NY actual, publicación/lectura remota ni sesiones autónomas.
- **Integración externa:** PR #3 en GitHub sigue abierto en HEAD `75c1d992`, base `25ec6a3`; el merge con `main` `5b2a882` existe únicamente en el checkout local hermano (`ed9f4a3`). No hubo push. `ict3-validation.yml` se dispara en pull_request contra `main` y push a `main`; no lo activé manualmente.
- **Siguiente paso:** integrar el commit Dukascopy del worktree con el merge local revisable del PR, verificar el checkout operativo/configuración DEMO sin exponer secretos, y después ejecutar capturas nuevas dentro de ambas ventanas. Publicación remota y recurrencia 10/10 siguen pendientes.
