# Bitácora IA — SMC 3.0

Registrar cada cierre documental o técnico con estado, evidencia, límites y
siguiente paso. Fechas y horas en America/Guayaquil.

## 2026-12-08 10:56 — Reportes parciales publicados en rama de evidencia

- **Objetivo:** subir los cortes recuperados de Londres y Nueva York sin
  presentar cobertura incompleta como corte oficial.
- **Estado:** `PUBLISHED_AS_PARTIAL_EVIDENCE`, `VERIFIED_REMOTE`. La rama remota
  `reports/ict3-partial-20261208` contiene el commit
  `25ec6a3d242f1c85faa2581b746c2b62f2edd004`; GitHub devolvió los dos
  manifiestos desde esa rama. El formulario de PR fue mostrado pero no se
  envió; no existe PR nuevo confirmado.
- **Londres remoto:**
  `local_recovery_e6244f7d9f2c4272aa542a07cbd378c0`, 192 entradas, 31/33
  exportados, dos no disponibles, `validation_status=PASS` estructural,
  `OBSERVE_ONLY_NO_ORDER`.
- **Nueva York remoto:**
  `local_recovery_45a9dd6415eb4bf781effdf437b87a67`, 193 entradas, 31/33,
  `validation_status=PARTIAL`, `publishable=false`, procedencia de reloj
  `LIVE_TICK_VERIFIED_SAME_DATE`.
- **Protecciones:** el commit añadió 387 archivos y solo incluye esos dos
  directorios. No modificó `reports/ict3_london/latest.json` ni
  `reports/ict3_newyork/latest.json`; ambos siguen en sus fechas oficiales
  anteriores. No se enviaron órdenes y no se mapearon activos por semejanza.
- **Evidencia:** revisión independiente final `GO`; suite local
  `376 passed, 7 skipped`; los manifiestos remotos se leyeron desde la rama
  publicada. Los símbolos faltantes son `UKOUSD` y `USOUSD`.
- **Siguiente paso:** abrir/enviar el PR de la rama si se desea integrar la
  evidencia en `main`. Mantener los punteros oficiales bloqueados hasta tener
  una captura 33/33 y semántica de publicación equivalente.

## 2026-12-08 10:42 — Aritmética explícita de `snapshot_global.md`

- **Objetivo:** eliminar la ambigüedad de auto-inclusión en el total textual
  del informe global de Londres y regenerar una evidencia local del corte
  2026-12-08 sin publicación.
- **Estado:** `IMPLEMENTED`, `VERIFIED`.
- **Cambios:** `tools/london/export_london.py` conserva los totales calculados
  antes de crear `snapshot_global.md`, declara que esos 191 archivos y
  22,320,778 bytes excluyen el propio informe e identifica por separado el
  conteo completo de 192 entradas del manifiesto. Se añadió una prueba focal en
  `tools/london/tests/test_local_recovery.py` que deriva la frase exacta desde
  los bytes y conteos reales del manifiesto.
- **Nuevo reporte local:**
  `reports/ict3_london/snapshots/2026-12-08/local_recovery_e6244f7d9f2c4272aa542a07cbd378c0/`.
  Se generó con la misma fecha y offset explícito 7200 s, cuenta protegida y
  DEMO, `--historical-recovery --no-publish`;
  `LIVE_TICK_VERIFIED_SAME_DATE`. Resultado: 31/33 exportados,
  `validation_status=PASS`; no se alteró Nueva York, el snapshot canónico ni
  `latest.json`.
- **Integridad:** 192 archivos físicos no manifiesto y 192 entradas; ambos
  conteos, `total_bytes=22323496`, y todas las longitudes y SHA-256
  coincidieron. El propio informe mide 2,718 bytes; por tanto los totales
  publicados antes de su auto-inclusión son 191 archivos y 22,320,778 bytes.
- **Pruebas:** focalizadas 2 aprobadas; suite completa
  `376 passed, 7 skipped, 5 warnings`. `git diff --check` correcto.
- **Límite:** Windows bloqueó el binario de Graphify por Control de
  aplicaciones; el grafo fuente quedó actualizado, pero el índice generado no
  se regeneró.
- **Siguiente paso:** conservar el reporte como evidencia local no publicada.

## 2026-12-08 10:31 — Protección íntegra del `run_log` de Londres

- **Objetivo:** corregir la recuperación histórica local para que
  `run_log.json` quede protegido por el manifiesto antes de materializar el
  bundle, sin mutar archivos posteriores a la generación de hashes.
- **Estado:** `IMPLEMENTED`, `VERIFIED`. `run_pytest_invariants()` se ejecuta
  antes de `build_bundle`; `run_log.json`, `freshness_report.json` y
  `recovery_metadata.json` se construyen e incluyen juntos como `extra_files`.
  Se retiraron las mutaciones de `bundle["files"]` y `bundle["manifest"]`
  posteriores al build. El mismo orden se aplicó al flujo diario no publicado.
- **Pruebas:** Londres focalizado
  `test_local_recovery.py + test_publication_provenance.py`: 58 aprobadas.
  Suite completa: `375 passed, 7 skipped, 5 warnings`; `git diff --check`
  correcto. Se añadió cobertura de inclusión de `run_log.json`, coincidencia
  de bytes/SHA-256 y correspondencia exacta entre manifiesto y todos los
  archivos físicos no manifiesto, conservando no sobrescritura, identidad
  canónica, `latest` y publicación deshabilitada.
- **Nuevo reporte local único:**
  `reports/ict3_london/snapshots/2026-12-08/local_recovery_7fe9c288ae2e457296e8ea808a177101/`.
  Generado con fecha `2026-12-08`, offset explícito 7200 s,
  `--historical-recovery --no-publish`; `validation_status=PASS`, 31/33
  exportados y dos ausentes (`UKOUSD`, `USOUSD`). La evidencia de reloj es
  `LIVE_TICK_VERIFIED_SAME_DATE` con 31 símbolos y medición cruda 7199 s.
- **Integridad:** el manifiesto enumera 192 archivos no manifiesto y hay
  exactamente 192 archivos físicos; `file_count=192`,
  `total_bytes=22347888`, y las 192 comprobaciones de tamaño/SHA-256 pasaron.
  `run_log.json` está incluido con tamaño y hash coincidentes.
- **Seguridad:** no se publicó, no se actualizó `latest.json`, no cambió el
  snapshot canónico ni Nueva York y no se enviaron órdenes.
- **Límite:** Graphify `update .` volvió a ser bloqueado por Control de
  aplicaciones al ejecutar el binario del checkout vecino; el índice generado
  no fue regenerado.
- **Memoria:** handoff sanitario guardado en Engram
  `msg_uV6SDpVL_VCpSH3I_X3Yj`.
- **Siguiente paso:** revisar este worktree de forma independiente antes de
  cualquier integración o publicación.

## 2026-12-08 10:05 — Recuperación local histórica de Nueva York

- **Objetivo:** recuperar el corte 2026-12-08 08:15 America/New_York desde
  MT5 con fecha/offset explícitos, sin publicación ni mutación de `latest`.
- **Estado:** `IMPLEMENTED`, `VERIFIED` y `PARTIAL`. Cuenta y modo DEMO se
  verificaron antes de las lecturas; se conservó
  `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`. No se enviaron órdenes.
- **Cambios:** `tools/ny/export_newyork.py`, `tools/ny/run_daily.py`,
  `tools/ny/test_historical_recovery.py` y `tools/ny/README.md`. Se reutilizaron
  el exportador, frescura, resolución estricta y guarda de cuenta compartidos.
  No se portó el publicador, scheduler, tarea ni servicio NY.
- **Evidencia:** ruta inmutable
  `reports/ict3_newyork/snapshots/2026-12-08/local_recovery_45a9dd6415eb4bf781effdf437b87a67/`.
  33 solicitados; 31 exportados; 0 stale; 2 no disponibles (`UKOUSD`,
  `USOUSD`). Las 31 M15 exactas 08:00-08:15 fueron verificadas sin look-ahead.
  Reloj: `max_last_tick_time`, 31 símbolos útiles, offset 7200 s
  (medición cruda 7199 s), procedencia `LIVE_TICK_VERIFIED_SAME_DATE`.
  `manifest.json` enumera 193 archivos y la comprobación local de sus 193
  tamaños/SHA-256 terminó sin diferencias.
- **Seguridad de resultado:** `validation_status=PARTIAL`, `validation_ok=false`,
  `publishable=false`. La ruta `newyork_0815` y `latest.json` no cambiaron; el
  archivo `latest.json` conserva su fecha anterior al 08-12. Los motivos de
  ausencia son explícitos y no se adivinaron equivalentes de broker.
- **Pruebas:** focalizadas: 78 PASS; suite completa:
  `374 passed, 7 skipped, 5 warnings`; `git diff --check` y `py_compile` PASS.
  Los cinco avisos Pandas4 son no fatales.
- **Límite:** Graphify `update .` se intentó tras este registro; el ejecutable
  del checkout vecino fue bloqueado por Control de aplicaciones, por lo que el
  grafo generado no se regeneró. El resultado NY permanece local y no operable
  como publicación.
- **Memoria:** handoff sanitario guardado en Engram
  `msg_mCtGcScDhX_LFQZnVGk5E`.
- **Siguiente paso:** regenerar Graphify cuando Windows permita ejecutar su
  binario y guardar el handoff sanitario en Engram. No publicar ni actualizar
  `latest`.

## 2026-12-08 09:45 — Resolución estricta y recuperación local verificada

- **Objetivo:** recuperar el corte Londres 08:15 sin adivinar símbolos ni
  desactivar guardas, conservando nombres canónicos y la naturaleza no publicada.
- **Estado:** `IMPLEMENTED` y `VERIFIED` localmente. No se enviaron órdenes,
  no se publicó y no se modificó `latest.json`; el intento fallido canónico no
  fue tocado.
- **Resolución de símbolos:** se implementaron tres alias verificados:
  `GER30 -> DE40`, `NDX100 -> USTEC` y `SPX500 -> US500`. Solo se aceptan con
  descripción exacta, instrumento no personalizado y sin expiración.
  `UKOUSD` y `USOUSD` permanecen `SYMBOL_MISSING`; no se mapeó `USOI` ni `WTI`.
- **Reloj:** la recuperación histórica exige evidencia `max_last_tick_time`
  dentro de la conexión activa y verificada, al menos un símbolo utilizable,
  offset medido igual al explícito y misma fecha UTC de corte, sistema y
  generación. La evidencia registrada usa
  `LIVE_TICK_VERIFIED_SAME_DATE`.
- **Evidencia local:** se creó solo el intento
  `reports/ict3_london/snapshots/2026-12-08/local_recovery_f1b056197dda41659ca0f66f813cf02d/`.
  Validación `PASS`; 31/33 exportados; 2 ausentes (`UKOUSD`, `USOUSD`);
  31 símbolos participaron en la evidencia del reloj con offset 7200 s.
  Los 124 estados disponibles son `PARTIAL_FEED`, por lo que el corte sigue sin
  cobertura completa de frescura.
- **Pruebas:** Londres `104 passed`; suite completa `363 passed, 7 skipped`;
  `git diff --check` correcto. Los skips corresponden a pruebas interactivas
  Windows/IPC autorizadas y hay 5 avisos Pandas4 no fatales.
- **Siguiente paso:** no publicar ni promover este snapshot; reconciliar el
  equivalente CFD de los dos símbolos ausentes únicamente con evidencia de
  broker verificable.

## 2026-12-08 09:07 — Recuperación local parcial y estado de consolidación

- **Objetivo:** probar el corte de Londres del 08-12 con el perfil vigente,
  manteniendo la validación de identidad y DEMO; comprobar Nueva York después
  de su ventana y actualizar la auditoría integral.
- **Estado:** `PARTIAL`. El perfil activo coincidió con el perfil privado DEMO
  durante esta captura. `OBSERVE_ONLY_NO_ORDER` se mantuvo; no se enviaron
  órdenes.
- **Recuperación local:** el intento canónico se guardó en
  `reports/ict3_london/snapshots/2026-12-08/local_recovery_1ebb3c0ec9124e1b8ace89941392d676/`.
  Corte: 03:15 Ecuador; generación: 08:55:54 Ecuador. Se exportaron 28/33
  símbolos; `GER30`, `NDX100`, `SPX500`, `UKOUSD` y `USOUSD` no existen en el
  terminal. Los 112 estados de cobertura recuperados son `PARTIAL_FEED`; los
  otros 20 son `SYMBOL_MISSING`. El `validation.json` pasó sus controles
  estructurales, pero no certifica una cobertura fresca y completa.
- **Alias del broker:** una consulta de nombres bajo la misma guarda encontró
  candidatos como `UK100`, `WTI` y `US30M`, pero no una correspondencia
  verificada para los cinco símbolos ausentes. No se sustituyó ni amplió el
  catálogo por semejanza de nombre.
- **Privacidad histórica:** se confirmó un identificador de cuenta DEMO sin
  enmascarar en `auditorias/run_20261204T122526Z/intervention_process_evidence.json:8`,
  `auditorias/run_20261204T122526Z/T22_T24_resumen.txt:20` y
  `SMC3.0-ict3-m15-isolated/ICT3_M15_INTEGRATION_AUDIT.md:44`. No se halló una
  credencial; la exposición externa no está verificada. Se preservaron los
  originales y no se republicarán hasta acordar saneamiento compatible con la
  trazabilidad histórica.
- **Procedencia e integridad:** el offset explícito de 7200 s conserva la marca
  `OPERATOR_SUPPLIED_UNVERIFIED`; no acredita el reloj del broker para esa
  fecha. Los 173 archivos del manifiesto coinciden en tamaño y SHA-256. El
  modo es `OBSERVE_ONLY_NO_ORDER` y el perfil declarado es D1/H4/H1/M15.
  La publicación y la actualización de `latest.json` estuvieron deshabilitadas.
  El intento fallido canónico original sigue intacto.
- **Intento interrumpido:** una primera invocación usó una lista no canónica y
  fue detenida al contrastarla con el catálogo. Se ejecutó bajo las mismas
  guardas; no dejó snapshot ni modificó punteros. La recuperación final usó el
  catálogo canónico.
- **Nueva York/GitHub:** se leyó `main` directamente en GitHub (`3932348`).
  `reports/ict3_newyork/latest.json` sigue en 01-12
  (blob `8604a44b6ea679987af3c71b8a399ad488c6b7b5`); no existe corte del 08-12.
  El puntero remoto de Londres sigue en 02-12 (blob
  `9bcb7fe86beeeeef6b1d3f924235788fabb7a049`). PR #2 está fusionado; `c70e65b`
  sigue en su rama separada, sin PR propio ni integración posterior.
- **Verificación:** `pytest -q tools/london/tests`: 92 aprobadas;
  `pytest -q -rs`: 351 aprobadas, 7 omitidas; `unittest discover -v`: 223
  correctas, 2 omitidas; suite opt-in Windows lifecycle/IPC: 36 aprobadas.
  GUI opt-in: 1 aprobada y 1 omitida por restricción de foreground de Windows.
  `git diff --check`: correcto; 173/173 hashes y tamaños del manifiesto
  verificados. El listener 8766 seguía ausente a las 09:02 Ecuador. No se
  repitió la prueba de transición de vela M15 ni se publicaron archivos.
- **Auditoría de 20 secciones:**

  | Sección | Estado | Evidencia o bloqueo actual |
  | --- | --- | --- |
  | 1. Reglas generales | IMPLEMENTED | Observe-only y no-órdenes preservados; falta cierre integral. |
  | 2. Agentes | PARTIAL | La tarea de cuenta terminó; las fases especializadas restantes no están reactivadas ni certificadas. |
  | 3. Inventario y protección | PARTIAL | Inventario previo sin movimientos; backup/rollback de producción pendientes. |
  | 4. Ramas Git | BLOCKED | `c70e65b` no tiene PR propio ni está integrado en `main`. |
  | 5. Carpeta raíz | PENDING | No se movieron archivos; falta reconciliar dependencias y tareas Windows. |
  | 6. Contrato ICT3 | PARTIAL | Rutas revisadas limitan el perfil a D1/H4/H1/M15; falta validación live completa. |
  | 7. Motor y detectores | PARTIAL | Pruebas focales aprobadas; histórico y OOS quedan pendientes. |
  | 8. Cuenta MT5 | VALIDATED | Identidad, servidor y DEMO coincidieron durante la recuperación guardada. |
  | 9. Históricos | PARTIAL | Londres local: 28/33; cinco símbolos ausentes y ninguna cobertura fresca completa. |
  | 10. Servidor | BLOCKED | Sin PR/merge del supervisor, sin listener 8766 y sin despliegue. |
  | 11. Watchlist | BLOCKED | Cinco símbolos no disponibles; candidatos del terminal sin correspondencia verificada; política dinámica/ranking sin resolver. |
  | 12. Publicaciones | BLOCKED | Londres solo local y parcial; Nueva York sigue en 01-12; no se publicó nada. |
  | 13. Automatización | PENDING | Tareas y rutas Windows por reconciliar; dos cierres M15 automáticos sin certificar. |
  | 14. Seguridad | PARTIAL | Identificador DEMO sin enmascarar confirmado en evidencia histórica; no hay credencial confirmada ni exposición externa verificada. Saneamiento aprobado y auditoría integral pendientes. |
  | 15. CI/CD y regresión | PARTIAL | Pytest 351/7 omitidas, unittest 223/2 omitidas y lifecycle/IPC 36/36; una prueba GUI omitida por limitación de foreground y CI remoto pendiente. |
  | 16. Memoria y documentación | IMPLEMENTED | Bitácora, grafo fuente, Engram y Graphify actualizados; extracción semántica documental pendiente. |
  | 17. Despliegue y certificación | BLOCKED | Falta integración, backup/rollback y dos cierres M15 reales. |
  | 18. Aceptación | BLOCKED | No se satisfacen ni demuestran todos los criterios obligatorios. |
  | 19. Auditoría independiente final | PENDING | No se ejecutó una auditoría integral independiente. |
  | 20. Informe final | PARTIAL | Este cierre conserva límites y evidencias; no equivale a certificar ICT3 completo. |

- **Siguiente paso:** mantener el reporte local sin publicarlo; verificar el
  mapeo de los cinco símbolos ausentes y la procedencia del offset. Después revisar e integrar
  el supervisor mediante PR y superar CI antes del despliegue o certificación.
  Mantener `OBSERVE_ONLY_NO_ORDER`.
- **Grafo:** Graphify `update .` terminó a las 09:03 Ecuador con código 0:
  1166 nodos, 2973 aristas y 60 comunidades. La extracción semántica documental
  no se ejecutó.

## 2026-12-07 18:52 — Consolidación integral ICT3 en curso

- **Objetivo:** retomar el mandato original de 20 secciones sin confundir el
  cierre del supervisor con la entrega integral.
- **Estado:** `IN_PROGRESS`; despliegue y publicación nuevos `BLOCKED`.
- **Git:** PR #2 fusionado a `main` `3932348`; no existe PR del supervisor.
  Rama local `consolidate/ict3-integral-20261207` creada desde `c70e65b`,
  descendiente de ese `main`. Los worktrees, cambios locales y ramas existentes
  se conservaron. Aún no se ha publicado un PR para la rama integral.
- **Cambios locales:** validación OOS y API del perfil D1/H4/H1/M15; recuperación
  selectiva de verificación criptográfica de ICT2; reconciliación parcial de
  Londres con captura y publicación bloqueadas; restauración de cuatro
  directorios históricos originales sin modificar punteros `latest`.
- **Evidencia histórica:** 820 archivos restaurados corresponden a sus blobs
  originales y 813 entradas de manifiesto pasaron las comprobaciones de tamaño
  y SHA-256. El snapshot de Nueva York conserva `READ_TEST_ONLY`. Ocho CSV
  históricos de EURUSD/GBPUSD y el perfil autorizado coinciden con sus
  manifiestos; la cuenta de origen y cobertura completa no están demostradas.
- **Verificación remota:** se obtuvieron archivos oficiales de GitHub fijados
  al commit `3932348`; los manifiestos y contenidos de Londres 02-12 08:15,
  Nueva York 01-12 08:15 y Asia 30-11 verificaron respectivamente 203/203,
  202/202 y 36/36 entradas, con SHA-256 y tamaño. Los 820 archivos restaurados
  también coinciden con archivos remotos fijados a commits de origen. Asia no
  tiene puntero `latest`. Integridad no demuestra procedencia de la cuenta.
  Los SHA-256 siguientes corresponden a los bytes originales de cada manifiesto:

  | Manifiesto remoto | SHA-256 |
  | --- | --- |
  | [Londres 02-12 08:15](https://raw.githubusercontent.com/vjack666/SMC3.0/39323485d9529b03cf9ade1a138c3ebcca7aaf86/reports/ict3_london/snapshots/2026-12-02/london_0815/manifest.json) | `9836d47c938b581c92e37fe2da84d16600a7a95365eb10c26ab98deee8249579` |
  | [Nueva York 01-12 08:15](https://raw.githubusercontent.com/vjack666/SMC3.0/39323485d9529b03cf9ade1a138c3ebcca7aaf86/reports/ict3_newyork/snapshots/2026-12-01/newyork_0815/manifest.json) | `da8402991fac388e20855453f8022b801446e11f3fea5d1bd3be89089ca924db` |
  | [Asia 30-11 cierre](https://raw.githubusercontent.com/vjack666/SMC3.0/39323485d9529b03cf9ade1a138c3ebcca7aaf86/reports/ict3_asia/snapshots/2026-11-30/asia_close/manifest.json) | `73ec375abeba272f404c02e8589287bacb4370cb3359dbb78596a5e6d39f2548` |

  Las entradas de los manifiestos se verificaron con normalización CRLF/CR a LF,
  según el contrato de esas evidencias; sus tamaños también coincidieron.
- **Pruebas finales de regresión:** `pytest -q -rs`: 333 passed, 7 skipped;
  `unittest discover -v`: 223 OK, 2 skipped;
  compileall, `node --check app.js` y `git diff --check`: PASS. Las cinco
  pruebas Windows IPC/lifecycle y las dos GUI se ejecutaron aparte con opt-in:
  5 passed y 2 passed antes de la última corrección aislada del cargador ICT2.
  Hubo cinco advertencias no fatales de pandas en ICT2.
- **Operación:** a las 19:23 no había listener en 8766. La comparación directa
  confirmó login, servidor y modo DEMO autorizados; la configuración privada
  del diario corresponde a otra identidad. Se corrige así la inferencia
  anterior que confundió esa discrepancia con la identidad de la terminal.
  No se consumen ni se publican datos nuevos hasta resolver la configuración.
  No hay despliegue ni dos cierres M15 certificados.
  Las tareas Windows existentes apuntan a un launcher ausente en la carpeta
  estable y requieren reconciliación antes del despliegue.
- **Grafo y memoria:** se actualizó el grafo fuente y Graphify regeneró el
  índice de código local: 1160 nodos y 2962 relaciones. El comando distingue
  esta actualización de la extracción semántica documental, no realizada.
  Los avances y bloqueos se registran en Engram Cloud.
- **Auditoría del mandato:**

  | Sección | Estado | Pendiente o evidencia |
  | --- | --- | --- |
  | 1. Reglas generales | IN_PROGRESS | Preservación y observe-only aplicados; cierre integral pendiente. |
  | 2. Agentes | IN_PROGRESS | Auditorías y tareas especializadas ejecutadas; falta certificación final. |
  | 3. Inventario y protección | IN_PROGRESS | Worktrees y puerto inspeccionados; respaldo y restauración de producción sin validar. |
  | 4. Ramas Git | IN_PROGRESS | Supervisor incluido en rama local; otras ramas requieren reconciliación. |
  | 5. Carpeta raíz | IN_PROGRESS | Inventario realizado; tareas y rutas de producción pendientes. |
  | 6. Contrato ICT3 | IN_PROGRESS | Rechazo OOS y API comprobado; faltan otros flujos y validación live. |
  | 7. Motor y detectores | IN_PROGRESS | Pruebas causales previas; persisten límites de continuidad y reglas no calibradas. |
  | 8. Cuenta MT5 | IN_PROGRESS | Login, servidor y DEMO verificados; configuración del diario no coincide. |
  | 9. Históricos | IN_PROGRESS | Ocho CSV verificados por hash; origen autorizado y huecos sin demostrar. |
  | 10. Servidor | IN_PROGRESS | Supervisor integrado y pruebas Windows aprobadas; sin despliegue certificado. |
  | 11. Watchlist | BLOCKED | No hay política definida de admisión dinámica ni ranking entre símbolos; falta catálogo live. |
  | 12. Publicaciones | BLOCKED | Evidencia histórica parcialmente restaurada; captura y recuperación nuevas requieren procedencia. |
  | 13. Automatización | IN_PROGRESS | Rutas y tareas existentes sin reconciliación ni ejecución autónoma demostrada. |
  | 14. Seguridad | IN_PROGRESS | Revisión focal sin vulnerabilidades confirmadas; auditoría histórica exhaustiva pendiente. |
  | 15. CI/CD y pruebas | IN_PROGRESS | Suites y opt-ins probados; protección de main y revisión final pendientes. |
  | 16. Memoria y documentación | IN_PROGRESS | Engram y grafo fuente actualizados; extracción semántica documental pendiente. |
  | 17. Despliegue y certificación | BLOCKED | Faltan cuenta autorizada, integración completa, rollback y dos cierres reales. |
  | 18. Aceptación | IN_PROGRESS | No se cumplen ni demuestran todos los criterios obligatorios. |
  | 19. Auditoría independiente final | NOT_STARTED | Revisiones focales no sustituyen la certificación integral. |
  | 20. Informe final | IN_PROGRESS | Entrega parcial con bloqueos; falta evidencia operacional y remota final. |

- **Siguiente paso:** completar la reconciliación y el PR de consolidación;
  definir admisión y ranking sin inventar reglas estratégicas; conectar
  privadamente la cuenta autorizada antes de consumir o publicar datos.
  No enviar órdenes.

## 2026-12-07 18:49 — Aislamiento de imports ICT2 verificados

- **Objetivo:** impedir que módulos `engine.*` o `tools.*` ya presentes en
  `sys.modules` desde otra instalación se reutilicen después de verificar el
  checkout ICT2 fijado.
- **Estado:** `PARTIAL` por cierre de memoria/grafo; la corrección está
  `IMPLEMENTED_AND_VERIFIED`.
- **Cambios:** `ict.py` sincroniza la carga, elimina solo módulos ajenos a los
  namespaces ICT2 `engine.*` y `tools.*`, prioriza el source fijado y comprueba
  el origen de cada módulo y paquete padre antes de devolver funciones. Se
  conserva la limpieza previa de `tools.*` y la comprobación de HEAD Git real.
  `test_engine_identity.py` reproduce módulos cacheados desde otro root y
  comprueba que las funciones proceden del source fijado sin alterar un paquete
  ajeno.
- **Evidencia:** `python -m pytest -q -p no:cacheprovider
  test_engine_identity.py`: 9 passed; `git diff --check`: PASS; Graphify
  `update .`: código 0, 1130 nodos, 2904 relaciones. Dos advertencias Pandas4
  no fatales del ICT2.
- **Límites:** `docs/AI_MEMORY_GRAPH.md` ya tenía cambios preexistentes y se
  dejó intacto; no se pudo guardar el handoff en Engram porque esta sesión no
  expone una herramienta de escritura `mem_save`.
- **Siguiente paso:** cuando se autorice integrar los cambios preexistentes
  del grafo, añadir la relación de identidad de imports y guardar el handoff
  mediante `mem_save`.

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

## 2026-12-08 08:35 Ecuador — Perfil DEMO y recuperación histórica local

- **Objetivo:** usar el perfil privado vigente del monitor, proteger lecturas
  y permitir un intento local distinto para el corte original de Londres.
- **Estado:** implementado y verificado offline; operación real no comprobada.
- **Cambios:** `diario.py` exige perfil explícito DEMO e identidad y modo
  coincidentes antes de lecturas; `tools/london/run_daily.py` habilita solo
  recuperación histórica con `--no-publish`, fecha y offset explícitos.
  Cada intento tiene nombre único, marca temporal real y etiqueta local.
  La procedencia histórica del offset sigue sin verificar. No se toca el
  snapshot canónico ni `latest`; la publicación permanece bloqueada.
- **Evidencia:** 57 pruebas offline aprobadas y 2 excluidas con pytest sobre
  `test_local_recovery.py`, `test_publication_provenance.py` y
  `test_real_exporter_limits.py`, selector `not opening_proof`. Se verificaron
  identidad, modo, orden de acceso, `.git` como archivo, preservación y marcos
  D1/H4/H1/M15 con simulaciones. El usuario comunicó haber confirmado la
  identidad vigente; esta tarea no la reconectó ni la verificó.
- **Límites:** sin MT5, velas, despliegue, publicación, activación de tareas
  ni modificación de diarios o informes reales. No se ejecutó una prueba de
  transición M15. El perfil se referencia fuera del worktree, no se copia.
- **Grafo:** `graphify update .` terminó con código 0; índice local de código
  regenerado. El extractor no realizó extracción semántica documental y la
  allowlist no incluye `tools/london`.
- **Siguiente paso:** validar por separado la procedencia del offset histórico
  antes de cualquier captura local autorizada; no habilitar publicación.
