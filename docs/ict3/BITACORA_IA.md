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


## 2026-12-11 — Prototipo aislado de portabilidad de símbolos

- **Objetivo:** prevenir mezclas de series al instalar ICT3 en otra computadora o cambiar broker/proveedor.
- **Estado:** prototipo aislado, gate integrado al colector en la rama de trabajo; no integrado al checkout principal.
- **Cambios:** `tools/provider_symbol_resolver.py` solo habilita descarga con binding revisado por proveedor/servidor y coincidencia exacta de tipo de instrumento, subyacente, moneda, tamaño contractual y base de precio. Nombres solo generan candidatos; minis no quedan autoasignados. `docs/ict3/PORTABILIDAD_PROVEEDORES_Y_SIMBOLOS.md` documenta onboarding y fail-closed.
- **Verificación:** `py_compile` PASS; ejemplo de US30M no revisado bloqueado; mismatch contractual bloqueado. No conexión MT5/red ni descarga.
- **Siguiente:** incorporar un registro versionado con fichas reales verificadas por proveedor; conectar descubrimiento a adaptadores; añadir recepción/config portable con recibo, calendario, timezone y hash antes de integrar al árbol final.

- **Extensión:** `tools/provider_symbol_registry.example.json` documenta identidades canónicas, alias conocidos y frases de descubrimiento; se mantiene vacío de bindings aprobados para no simular equivalencias que no han sido revisadas. La búsqueda por términos produce sugerencias (incluidos mini parecidos) y conserva `download_allowed=false`. Ejemplo local confirmó US30 y US30M como candidatos que requieren revisión; ningún binding se seleccionó.

- **Preflight común:** agregados `provider_preflight.py` y `provider_inventory.schema.json` para separar la captura específica de cada proveedor de la decisión de identidad. La compilación pasó; fixture sin binding y fixture con mismatch devolvieron `BLOCKED_REVIEW`, sin autorizar descarga. Pendiente conectar como gate obligatorio al colector y crear adapters por proveedor.

- **Gate del colector integrado en scratch:** `provider_archive_two_years.py` ejecuta descubrimiento MT5 y B4 preflight antes de `copy_rates_range`; exige server/DEMO, binding de los 31 IDs, y reporte fuera del dataset. CSV/manifest retienen ID lógico y símbolo del proveedor. Registro versionado `provider_symbol_registry_metaquotes_demo.json` anclado a MetaQuotes-Demo build 6389. Preflight 31/31 READY en servidor aprobado; DifferentBroker-Demo 0/31 BLOCKED_REVIEW; `--help` PASS. No se descargaron velas ni se modificó el archivo activo. Falta integrar/revisar en el árbol final y desarrollar adaptadores no MT5.

- **Endurecimiento portable — 2026-12-11 09:20 America/Guayaquil:** el adaptador ahora puede capturar la identidad e inventario de un servidor DEMO inesperado para generar diagnóstico, pero el colector deja el informe `BLOCKED_REVIEW` y bloquea antes de `copy_rates_range` si no coincide con el servidor configurado. `--resume` exige igualdad de rango, hash de configuración de proveedor/servidor y hash del registro; si cambia el origen o el mapeo, exige un dataset nuevo para no mezclar feeds. El dataset anterior permanece separado e inmutable.
- **Verificación:** `py_compile` pasó con el Python del checkout base; preflight fixture MetaQuotes-Demo `31/31 READY_FOR_DOWNLOAD`. API MT5 simulada con `DifferentBroker-Demo`: se escribió el informe con identidad observada y `copy_rates_range` tuvo cero llamadas. Manifiesto de reanudación con hash de fuente previo fue rechazado antes de conectar. No se consultó MT5 real, no se descargó archivo y no se alteró el histórico activo.
- **Límite actual:** la configuración y el registro todavía contienen MetaQuotes-Demo solamente; Dukascopy conserva su fuente separada para Brent/WTI. Otro broker/proveedor requiere adapter y bindings revisados para todos los instrumentos, y un dataset/versionado nuevo. La captura de calendario/sesiones y recepción de cualquier formato/feed siguen sin implementarse; el nombre del símbolo nunca basta para autoautorizar.
- **Recibos portables:** el preflight externo ahora guarda también el inventario completo de los símbolos y especificaciones descubiertos, con SHA-256, para que otro servidor pueda revisarse sin repetir consultas ni inferir alias.
- **Graphify:** `update .` terminó con código 0 desde el worktree y reconstruyó 880 nodos, 2.181 aristas y 43 comunidades. El índice de código no incluye contenido documental; el grafo fuente sí registra las relaciones nuevas.
- **Siguiente paso:** revisar el diff aislado y crear el adapter de cada proveedor nuevo; solo después de aprobar contrato/calendario se agrega el binding y se captura un dataset nuevo.

## 2026-12-11 09:32 — Nueva adquisición local con recibos de proveedor

- **Objetivo:** rehacer dos años de histórico con el origen identificado y el nuevo gate de símbolos, manteniendo intacta la carpeta anterior.
- **Estado:** descarga íntegra; calidad `REVIEW_REQUIRED`; B4 sigue parcial.
- **Fuentes y rango:** MetaQuotes-Demo DEMO, terminal build 6389 / paquete MT5 Python 5.0.6231 para 31 instrumentos; Dukascopy `dukascopy-node@1.52.0`, bid, solo Brent y WTI. 2024-12-11 inclusive hasta 2026-12-11 exclusivo; temporalidades D1/H4/H1/M15. El preflight observó 13.166 símbolos y resolvió 31/31 bindings.
- **Destino aislado:** `datasets/ict3_history_2y_2024-12-11_2026-12-11_portable_v1/`; no se borró ni cambió el histórico anterior en el checkout principal. Recibos: `reports/provider_preflights/ict3_history_2y_2024-12-11_2026-12-11_portable_v1.json` y su `.inventory.json` externo.
- **Evidencia:** manifiesto SHA-256 `49ebd885f5a3448658d2d6384bb408a26a3bbf9b81c0f9483f720be4a3012bc4`; preflight SHA-256 `c1dd088ccced0a48518760c9fac9f73e7ab18644529a659153fcea12484d1574`. `download_status=COMPLETE`, 0 errores, 132 series, 3.284 CSV/2.141.039 filas (MT5 1.993.807; Dukascopy 147.232); 3.284/3.284 archivos existen y sus hashes coinciden; duplicados y OHLC inválido 0. Caché bruto Dukascopy conservado aparte y fingerprinted en el manifiesto: 1.512 archivos, 32.379.913 bytes; SHA agregado `70d2f603510054b53205f67bbd2ef8ff8ff3705061a9bb866fdff81a144d56cf`. Los recibos y el registro MT5 quedaron referenciados con rutas relativas al proyecto.
- **Comparación de contenido:** sobre los campos comunes, las 3.084 particiones MT5 y las 200 Dukascopy coinciden fila por fila con la carpeta anterior; MT5 añade `instrument_id` y `source_symbol`. La adquisición nueva deja evidencia de origen limpia, pero no altera la cobertura de precios. El índice de caché se añadió al manifiesto después de descargar, sin modificar velas; el manifiesto registra ese enriquecimiento.
- **Bloqueo de calidad:** 16 huecos largos siguen en los cuatro índices MT5, entre 48 y 55 días en julio-septiembre de 2025. Dukascopy no se usó como relleno. No hay calendario histórico versionado que permita clasificarlos; por eso `data_quality_status=REVIEW_REQUIRED`, status global `PARTIAL` y 0 segmentos aceptados B4.
- **Recreación/operación:** las series son velas históricas, no snapshots ICT3 contemporáneos ni prueba de operación en vivo. No se seleccionó el dataset para producción, no se cambió servidor/tareas y no se emitieron órdenes.
- **Impacto M3–M6:** M3 aún necesita verificar causalidad de BOS/CHOCH/FVG/OB/PDH/PDL/liquidez/retest/invalidation y cuatro gráficos reales del radar; la descarga no cubre eso. M4 permanece parcial por calendario y 16 huecos. M5: la suite sintética existente `python -m unittest test_ict3_oos -v` pasó 18/18 en esta rama; verifica replay por prefijos y exclusión de futuro, pero no procesa el archivo real. El replay real espera segmentos B4 aceptados y reglas causales de M3 congeladas. M6 no puede declararse release-ready mientras el replay y la evidencia operacional M2 10/10 sigan pendientes; suites previas de otro candidato no certifican esta nueva versión.
- **Revisión M3/M6 basada en fuente:** el código de motor conserva selector D1/H4/H1/M15 y cierre <= cutoff, pero esta revisión no ejecutó esa suite; el plan mantiene M3 `PENDIENTE`. La UI inspeccionada expone un canvas, sin radar y cuatro charts rendidos no evidenciados. Una integración offline previa (`scratch-v2`, 144 aprobadas + 1 omitida y warning) no corresponde al candidato actual. M6 exige repetir suites conjuntas, flujo proveedor→informe, restore/rollback y pruebas negativas en una versión integrada; no se cumplió aquí.
- **Delegación/modelo:** se solicitaron agentes con override GPT-6 Luna / medium para revisiones independientes; los resultados no expusieron metadatos de modelo/esfuerzo, así que la asignación no se reporta como verificada. Las conclusiones anteriores se apoyan en revisión de fuentes y evidencia local, no en una afirmación de modelo.

## 2026-12-11 10:05 — Verificación de fixtures B4 existentes

- **Origen de pruebas:** reutilicé `SMC3.0.worktrees/module3-historical-certification-20261209`, el candidato que cita el procedimiento B4; no se cambió ese worktree ni su código/datos.
- **Comando y resultado:** en esta rama se reutilizó el verificador B4 existente y sus helpers, extendiéndolos para aceptar el formato antiguo y el nuevo formato MT5 de 11 columnas. `PYTHONPATH=<worktree>\tools python -m pytest -q -p no:cacheprovider tools/tests/test_verify_ict3_history.py tools/tests/test_ict3_history_certification.py tools/tests/test_portable_archive_verifier.py` → **23 passed**.
- **Verificación del archivo real:** `reports/ict3_history_certification/portable_v1_verification.json`, SHA-256 `44f3ea7e3a908eed14a01c55cfc69ba86f86544b452331624643a73c4cca6707`; resultado `integrity=PASS`, 3.284/3.284 archivos, 187.329.074 bytes y 2.141.039 filas, cero issues. Los 1.512 archivos del caché también pasan hash/tamaño; preflight + inventario + registro de símbolos `PASS`; cero velas abiertas nominales al corte de rango. Verificador SHA-256 `3a315a8709b3f4ff65b0ac9c1f40586270e8186026b2267613fc9c6431e5ba39`.
- **Base temporal MT5:** la documentación oficial de MetaQuotes establece que `copy_rates_range` entrega tiempos `rate.time` en UTC; el colector guarda la época cruda y no aplica offsets históricos. `SymbolInfoSessionTrade` solo consulta horarios por símbolo y día de semana, ignorando la fecha. Esto no verifica el calendario histórico de sesiones/feriados/DST del broker para 2025.
- **Límite B4:** `coverage=PARTIAL`, 18.319 intervalos sobre un período nominal y 16 huecos de más de siete días; `replay_utc_eligibility=UNVERIFIED` y calendario de sesión sigue sin versión histórica. Integridad y preflight prueban los bytes/origen declarados, pero aún no clasifican cierres/huecos ni aceptan segmentos reales; B4 mantiene 0 segmentos aceptados.
- **Siguiente paso:** conseguir calendario/sesiones MetaQuotes versionado para clasificar los 16 intervalos (o aplicar exclusión segmentada permitida por B4) y DST; después probar cada segmento independiente, cuarentena warm-up, restore/replay offline determinista e inmutabilidad. Sin calendario real, gaps y sesiones intermedias siguen `REVIEW_REQUIRED`.
- **Siguiente aceptación:** aportar calendario MetaQuotes versionado para clasificar cierres, DST y los 16 intervalos (o aplicar exclusión segmentada permitida por B4); mantener las épocas API UTC sin offset inventado. Probar cada segmento independiente, cuarentena warm-up, restore/replay offline determinista e inmutabilidad del origen. Después medir OOS/walk-forward y reportar denominadores sin unir proveedores. M3 debe entregar contrato radar + cuatro gráficos causales. M6 debe repetir suites actuales y pruebas negativas con esta versión, sin atribuir histórico como prueba live. No autorizar reanudación cruzada entre datasets.

## 2026-12-11 10:15 — Sugerencias de símbolos al cambiar de bróker

- **Objetivo:** que la instalación detecte sufijos/prefijos típicos de símbolos nuevos y los muestre al revisar otro servidor, sin confundir semejanza de nombre con identidad contractual.
- **Cambio aislado:** `tools/provider_symbol_resolver.py` ahora lista candidatos plausibles por prefijo/sufijo incluso cuando falta el símbolo previamente asociado. El estado sigue siendo `CANDIDATES_REQUIRE_REVIEW`; `download_allowed=false`. Para una coincidencia contractual ausente, conserva también el nombre del binding previo. Ningún cambio al dataset, MT5, servidor, tareas ni checkout principal.
- **Verificación:** `pytest -q -p no:cacheprovider tools/tests/test_provider_symbol_resolver.py tools/tests/test_verify_ict3_history.py tools/tests/test_ict3_history_certification.py tools/tests/test_portable_archive_verifier.py` → **31 passed**. `py_compile` de resolver, preflight, adaptador MT5 y colector pasó; `git diff --check` pasó con advertencias CRLF existentes solo en los dos documentos previamente modificados.
- **Alcance:** se verificó la respuesta offline ante `EURUSDm`, otro servidor, proveedor nuevo, duplicados y cambios/incompletitud contractual. No se consultó un bróker ni se descargaron datos. El preflight acepta inventario neutral, pero adaptadores de API/formato arbitrarios siguen sin implementarse; MT5 es el único conectado al colector, y Dukascopy permanece limitado a Brent/WTI.
- **Pendiente de seguridad:** la detección automática propone; la aceptación automática de un binding de otro servidor sigue bloqueada intencionalmente porque puede cambiar contrato, precio base y calendario. El histórico nuevo continúa `PARTIAL`, 0 segmentos B4 aceptados. M3 no tiene aún radar/cuatro gráficos en la UI; M5 no tiene replay real elegible; M6 no está listo para release y depende además de la evidencia viva M2 10/10.
- **Siguiente paso:** generar el recibo del nuevo proveedor/servidor, verificar el contrato y su calendario, aprobar bindings versionados y usar otro `dataset_id`; antes de afirmar release, completar aceptación B4, replay real separado por proveedor, M3 y las suites M6 del candidato exacto.

## 2026-12-11 10:24 — Reanudación de pruebas M3 y ubicación del motor fijado

- **Objetivo:** reproducir la suite ICT3 del candidato exacto después de que la primera colección falló porque el worktree no traía el subrepositorio del motor ICT2.
- **Cambios aislados:** `ict.py` y `test_ict3_link.py` aceptan `ICT3_ICT2_SOURCE` como ruta opcional. La ruta por defecto no cambia. En cualquier ruta, `engine()` sigue rechazando toda revisión distinta de `f453bf2a9d35997cec774048a7ead25237399ac9`. El procedimiento de instalación quedó documentado en `PORTABILIDAD_PROVEEDORES_Y_SIMBOLOS.md`.
- **Fuente verificada:** el subrepositorio local original estaba limpio en el commit exacto `f453bf2a9d35997cec774048a7ead25237399ac9`. La copia del worktree omitía ese subrepositorio. Se intentó clonar localmente con objetos compartidos; el checkout falló porque Git LFS no pudo obtener un objeto de 92 MB (`EURUSD_M1.parquet`) que las pruebas no usan. No se descargó historia de mercado. Para la verificación se apuntó la variable a la fuente local limpia y se separaron las suites para evitar colisión entre dos paquetes Python llamados `tools`.
- **Resultado M3:** con `ICT3_ICT2_SOURCE` apuntando al commit fijado, 14 suites de motor, contrato, cutoff, lifecycle, replay sintético y UI: **158 passed, 1 warning** (deprecación pandas del motor fijado).
- **Resultado portabilidad/B4:** las 4 suites de tools, incluyendo las nuevas 8 pruebas de resolver: **31 passed**. `py_compile` de `ict.py`, `test_ict3_link.py`, resolver, preflight, adaptador MT5 y colector pasó. `git diff --check` pasó; Git solo avisó que normalizará LF→CRLF en dos documentos.
- **Límite:** un intento de colección conjunta mezcló namespaces `tools` entre ICT2 e ICT3 y falló al importar; al correr las suites por separado ambas pasan. El LFS faltante no afecta el motor de código usado; el worktree conserva una copia parcial local no operativa del subrepositorio creada por el intento de clonación. No se tocó el checkout principal ni se corrió el dashboard o MT5.
- **Estado M3/M4/M5/M6:** pruebas sintéticas causales aprobadas; aún no hay evidencia de radar ni cuatro gráficos ICT3 integrados/observados. B4 sigue con 0 segmentos aceptados por calendario/huecos. M5 no tiene replay real elegible. M6 no está listo para release y mantiene la dependencia independiente de evidencia viva M2 10/10.
- **Siguiente paso:** provisionar el subrepositorio fijado de forma portable y limpia en la instalación candidata; completar radar y contrato de cuatro gráficos con D1/H4/H1/M15; resolver calendario/huecos B4; después ejecutar replay real y la integración M6 sobre el mismo candidato, dejando M2 exclusivamente a su objetivo propietario.
