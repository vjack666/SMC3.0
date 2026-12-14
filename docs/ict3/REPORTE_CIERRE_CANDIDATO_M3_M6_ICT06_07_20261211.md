# Cierre del candidato ICT 3.0 — Módulos 3–6 / ICT-06 y ICT-07

**Fecha:** 11 de diciembre de 2026  
**Árbol:** worktree aislado `codex/ict3-06-07-20261211`  
**Base:** `6dd8c7f578047171454886a149c88bf89b539202`

## Resultado

El candidato deja verificado software de captura/exportación causal, gráficos multi-marco, replay sintético e integración no bloqueante ante un cambio de bróker. La suite amplia pasó **316 pruebas** con el pin ICT2 `f453bf2a9d35997cec774048a7ead25237399ac9`. Se usó un enlace temporal dentro del worktree para resolver ese pin durante la prueba; se retiró al finalizar y se comprobó su ausencia. Hubo una advertencia informativa de Pandas 4 en el motor ICT2.

Esto no acredita una captura live, operación de producción, aceptación B4 ni la meta M2 de 10/10. El candidato sigue aislado y no se publicó ni desplegó.

## Evidencia por módulo

### M3 — captura y gráficos

- `ict.capture_profile` toma una captura común D1/H4/H1/M15 y entrega al motor los mismos marcos cerrados que exporta. Las capturas de la API Python de MetaTrader5 declaran timestamps UTC y offset aplicado cero.
- La validación estricta rechaza OHLC inválido, timestamps repetidos o desordenados, barra futura/abierta, duración no nominal y solapes antes de producir sidecars o PNG.
- Los identificadores incluyen proveedor/símbolo real y canónico, servidor, revisiones, corte, OHLC, spread, precisión y tick; no incluyen credenciales.
- Los PNG tienen etiquetas visibles de símbolo, marco, proveedor, corte UTC y hora de Guayaquil. El renderizador no crea detectores de estructura paralelos.
- El import del motor conserva el paquete `tools` ya cargado y añade la ruta del pin sin borrar módulos vivos. Se comprobó el punto de entrada contra el pin ICT2 exacto.
- Pruebas focales finales de M3: **43 passed**; validación del renderer/captura: **26 passed** dentro del desglose focal reportado por su agente.

### M4 — archivo histórico y B4

- Archivo principal: **0/1.032 segmentos B4 aceptados**. Mantiene cobertura parcial y no es elegible para replay UTC certificado.
- El paquete MetaQuotes-Demo separado sirve únicamente de fixture para frontera de reloj. No prueba el exportador exacto ni el calendario versionado; no se usa para elevar B4 ni para un replay de estrategia.
- Evidencia anterior conservada en `DATA_AUDIT.md`: hashes y CSV del paquete concuerdan con normalización LF/CRLF; el hash del blob de `extract_mt5_data.py` no coincide con el declarado por el manifest. No se adivinó el productor.
- Pendiente preciso: recibo autoritativo que vincule la invocación, los bytes/hash del exportador y esos CSV, junto con calendario MetaQuotes-Demo versionado para clasificar los gaps.

### M5 — replay y fixtures

- La suite compara entradas distintas: historia completa y prefijo recortado más el primer sucesor; confirma las mismas velas cerradas en D1/H4/H1/M15.
- Ejecución focal: **4 passed**. La integración llama al motor ICT2 fijado y a los entry points reales de captura/exportación/render, con `read_bars` sustituido por fixture sintético. No representa mercado ni rendimiento de estrategia.
- Revisión del motor y de la fuente quedan separadas (`engine_revision` frente a `source_revision`). El fixture declara reloj no verificado como UTC.

### M6 — cambio de bróker y UTC

- La selección por instrumento resuelve nombres exactos o aliases inequívocos del contrato y excluye solo instrumentos ambiguos, faltantes o no utilizables.
- Ante transición de fuente, la UI informa una vez, conserva la serie anterior etiquetada como histórica durante calentamiento y sigue observando la fuente nueva. La transición simulada con nombres/precisiones distintos pasó; no hubo cambio de cuenta o bróker real.
- MT5 conserva epochs UTC de barras; el offset de ticks queda separado como corroboración de captura. Barras estrictamente descendentes se normalizan; mezcla y duplicados se rechazan.
- Pruebas focales M6/certificación: **48 passed**. La prueba E2E offline recorre el endpoint `/api/market` local y las funciones reales `readMarket`/`loadChart`: Alpha actual → Beta calentando con gráfico Alpha histórico → Beta actual con filas y marcadores → recarga sin aviso repetido. El test usa Node VM porque no hay navegador headless instalado; no se añadió dependencia.
- `source_id` incorpora servidor, contrato canónico↔real, precisión y tick, sin login ni terminal. Un cambio de instrumento en el mismo servidor no crea una transición falsa.
- La apertura usa epochs UTC sin offset diagnóstico. La certificación exige proveedor/API/revisión/semántica/offset/símbolos y hashes concordantes para MT5 y Dukascopy; ausencia o contradicción falla cerrada.
- Transición JavaScript, `node --check`, `py_compile` focal y `git diff --check`: PASS.

## Verificación conjunta

- `pytest -q` con el pin ICT2 exacto accesible solo durante la prueba: **349 passed, 1 warning**. No se excluyeron módulos.
- M3 focal: **43 passed**; M5 fixture/replay: **4 passed**; M6 + certificación: **48 passed**; E2E M6 (`pytest -q test_m6_ui_e2e.py`): **1 passed**.
- `node --check app.js`, `node --check test_m6_ui_e2e.js` y `node test_m6_source_transition.js`: PASS. El JavaScript de E2E se invoca con los parámetros del servidor/Host mediante su prueba pytest; no se ejecuta solo.
- El test de enlace importa ambas rutas `tools` en orden estable; pasa 24/24. La suite amplia se corrió después con el pin exacto enlazado temporalmente en el worktree y sin `PYTHONPATH` adicional; pasó completa. El enlace temporal se eliminó al terminar.
- No se inicializó MT5, no se capturó ni publicó, no se tocaron tareas, calendario, runtime, cuenta, órdenes ni producción.

## Dependencias y próximos checks de aceptación

1. Mantener este trabajo como **IMPLEMENTADO / VERIFICADO EN SOFTWARE AISLADO**. No marcar B4, ICT-06/07 operacional ni release/live-ready hasta reunir evidencia real autorizada.
2. M4: obtener el recibo de adquisición y calendario versionado citados arriba; entonces clasificar gaps y repetir el gate B4 sin sustituir ni modificar el archivo original.
3. ICT-06/07: en una ventana normal, una captura autorizada debe demostrar que motor, sidecars, manifest y cuatro charts comparten captura, corte y barras D1/H4/H1/M15; verificar los hashes, freshness, UTC y proveedor real por instrumento.
4. M2 conserva la propiedad de sus 10 sesiones live. Un test, fixture, replay histórico, diagnóstico fuera de ventana o resultado parcial no da crédito. Esperar sus artefactos live y lectura canónica remota para cualquier conclusión operacional.
5. Antes de cualquier despliegue previamente autorizado, comprobar la ventana segura, ausencia de captura activa, rollback, salud 8766, revisión activa, worker, feed MT5 y `OBSERVE_ONLY_NO_ORDER` con `entry_authorized=false`; rollback si un gate falla. La salud 8766 observada antes era NO CONFIRMADA.

**Estado final:** módulos 3–6 avanzaron y sus pruebas de software pasan en el candidato; B4 histórico continúa bloqueado por evidencia de procedencia/calendario, y toda certificación live/operacional depende de capturas autorizadas en ventanas reales. El objetivo completo no se declara cerrado.

## Coordinación posterior con M2 — 11 de diciembre, 17:46 UTC

M2 informó que promovió únicamente `tools/london/dukascopy_session.py` en el runtime canónico, con SHA-256 `d9f91facc58797d5db688695f0ccd2d8b7382c03b5f7c6dfc37acdd1f2cf853f`; su rollback previo tiene SHA-256 `d0215801d7096af67f89f740f15da983c3b7b25b323fca9da74195f373b313b1`. El preflight importó la ruta real dispatcher→runner→Dukascopy con `MT5.initialize` bloqueado. Según M2, no había captura/publicación activa, las tareas no cambiaron y el conteo sigue en 0/10. M2 conserva el runtime y las sesiones. El candidato M3–6 no modifica `dukascopy_session.py` y no se hará una promoción concurrente.

Después, M2 actualizó en este mismo candidato aislado el gate LIVE: las barras MT5 UTC requieren evidencia API y dos muestras crecientes del reloj UTC local; el tick del bróker queda como diagnóstico, no como requisito ni transformación de barras. Se conserva ventana LIVE, M15 cerrado al corte, frescura/cobertura, hashes, procedencia y gates de publicación/lectura. Se añadieron casos sin ticks y reloj local obsoleto; certificación/bar semantics pasó **35 pruebas** y la suite completa del estado combinado pasó **349 pruebas**, una advertencia Pandas4. No se tocó runtime/tareas con ese cambio.


### Fix M2 Dukascopy integrado al candidato único

Se integró el commit c029d42b4e85ffeb22d07d58a962d8a627d57f94 solo en el worktree aislado. `tools/london/dukascopy_session.py` coincide con el SHA-256 reportado por M2: d9f91facc58797d5db688695f0ccd2d8b7382c03b5f7c6dfc37acdd1f2cf853f. El código omite el fetch dominical de Brent de acuerdo con el horario oficial de Dukascopy y exige la apertura dominical real de WTI, preservando la M15 final exacta. [Horario oficial de Dukascopy](https://www.dukascopy.com/swiss/english/cfd/range-of-markets/). Pruebas Dukascopy + certificación: 43 pass; suite completa combinada: 349 pass, 1 warning Pandas4. Runtime y tareas sin cambios.


## Último preflight M2 — despliegue detenido

M2 revalidó en lectura: el candidato comparte exactamente el fix Dukascopy (SHA-256 d9f91facc58797d5db688695f0ccd2d8b7382c03b5f7c6dfc37acdd1f2cf853f; Git blob da5ea78479dedfef8bd4ee3a2f120e8b6ac49c0). Las cuatro tareas siguen Ready/Enabled, sin corrida activa; latest remoto no cambió (Londres 9-dic/190, NY 1-dic/202). El health preflight falla: 8766 no tiene listener y /api/health rechaza conexión. No se inicia servidor ni se despliega; reanudar solo tras ventana segura y health/worker/revisión/feed/guard PASS. M2 sigue en 0/10.



## Diagnóstico de health M2 — solo lectura

M2 reporta status=CIRCUIT_OPEN, mode=OBSERVE_ONLY_NO_ORDER, ntry_authorized=false, worker_pid=null y supervisor PID 3220. Su supervisor.log registra HEALTH_IDENTITY_MISMATCH, tres recuperaciones fallidas y MT5ConnectionError (mt5_connected=false). M2 no reinició ni reconectó MT5; el listener/health siguen abajo. El runtime checkout no contiene status.json ni supervisor.log en rutas versionadas/locales listables, así que este diagnóstico queda atribuido al reporte read-only de M2, no a lectura independiente de esos archivos. Despliegue detenido; no arrancar el servidor.



La lectura directa posterior de untime/ict3-server-lifecycle/status.json y supervisor.log confirma estos campos: CIRCUIT_OPEN, worker_pid=null, modo observe-only, ntry_authorized=false; el health guardó MT5ConnectionError/mt5_connected=false y tres recovery attempts fallidos. El evento worker_health_failed está timestamped 2026-12-11T08:57:15Z, equivalente a **03:57 Ecuador** (UTC−5), no 08:57 Ecuador. El listener sigue detenido; no se reinició ni reconectó MT5.



## Preflight feed M2 posterior — solo lectura

M2 reporta que, con el 	erminal64.exe ya abierto y Python/CWD del Scheduler, MT5.initialize respondió true, 	erminal_connected=true, servidor Demo MetaQuotes-Demo, y ticks disponibles en **31/31** instrumentos enrutados a MT5 tras resolver aliases explícitos. UKOUSD/USOUSD Dukascopy no forman parte de ese conteo. No consultó login/saldo ni OHLC; no cambió cuenta y cerró MT5 con shutdown. El health HTTP sigue rechazado por supervisor CIRCUIT_OPEN/worker nulo; por tanto el gate de despliegue sigue NO PASS. Esta evidencia es el preflight reportado por M2, no una repetición desde M3–6.



## Preflight M2 con intérprete y CWD de tareas

M2 informa que, usando el Python exacto y working directory de las tareas en runtime 6dd8c7f, xport_london.load_engine(root) e ict.engine() cargaron los cinco módulos del pin Git 453bf2a9d35997cec774048a7ead25237399ac9, con perfil D1/H4/H1/M15. No inicializó MT5 ni ejecutó captura; es preflight local sin live credit. El supervisor continúa CIRCUIT_OPEN y M2 mantiene tareas/runtime sin cambios y despliegue detenido.


## Revisión especializada final — 14 de diciembre de 2026

Revisiones no solapadas con agentes GPT-6 Luna, esfuerzo medio, en el worktree aislado. No hubo escrituras a runtime, tareas, cuenta, bróker, publicaciones ni producción; tampoco descargas, capturas live u órdenes.

- **M3 — verificado en software:** revisión de código confirma perfil D1/H4/H1/M15, marcos cerrados, captura compartida por motor/exportador, coordenadas soportadas por el motor y cuatro PNG más render specification. Pruebas focales test_ohlc_capture_render.py, test_bar_semantics.py, test_no_lookahead.py: **34 passed**. No prueba captura real ni equivalencia con feed operativo.
- **M4/B4 — parcial:** archivo principal en **0/1.032 segmentos aceptados**. Manifest marca calendario proveedor no verificado y replay UTC inelegible. El exportador local del paquete Demo coincide con el hash anotado, pero está sin seguimiento Git y no hay recibo contemporáneo hash-bound que pruebe que produjo esos CSV. Faltan calendarios MetaQuotes-Demo versionados para los gaps D1/H4. El paquete EURUSD separado solo vale como fixture de frontera UTC, no replay estratégico.
- **M5 — verificado como fixture sintético:** test_ict3_m5_engine_replay.py: **4 passed**. Prefijo/captura completa causales solo en D1/H4/H1/M15, velas cerradas y no-order. No es dato de mercado ni replay histórico/live; adaptador legado M5/M1 fuera de aceptación.
- **M6 — verificado offline:** test_m6_ui_e2e.py, test_m6_service_source.py, test_m6_mt5_feed.py, test_m6_market_endpoint.py, test_m6_source_change.py: **18 passed**. node --check app.js, node --check test_m6_ui_e2e.js y node test_m6_source_transition.js: PASS; el harness confirma un aviso por transición, deduplicación y etiqueta histórica durante calentamiento. No es cambio real de bróker/feed.
- **Árbol:** candidato df5e72d2755c46173f99e2d99aeb5c26c2ea29b9; git status --short y git diff --check estaban limpios después de las pruebas.
- **Siguiente aceptación:** recibo autoritativo/exporter→CSV/hash; calendario versionado para gaps D1/H4; evidencia programada y lectura remota M2; y captura autorizada que coteje motor→sidecars→manifest→4 charts en ventana segura, con health/worker/revisión/feed/rollback aprobados. B4 y certificación live/operacional siguen abiertos.
## Regresión completa repetida — 14 de diciembre de 2026

Se ejecutó la suite completa del candidato con el Python del proyecto: pytest -q -p no:cacheprovider → **349 passed, 1 warning** Pandas4 del pin. El pin ICT2 fijado f453bf2a9d35997cec774048a7ead25237399ac9 se verificó y enlazó temporalmente al mismo checkout que usa la prueba de integración; luego se quitó el junction, preservando intacto el pin compartido. Una primera repetición con junction a otro checkout de igual commit falló cerrada por comparar rutas de origen exactas (10 errores/1 fallo); repetir con la ruta exacta usada por el contrato dio 349/349. Esto fue diferencia del montaje de prueba, no cambio de código; se registra para reproducibilidad. Sin MT5, captura, publicación, runtime/tareas ni órdenes.