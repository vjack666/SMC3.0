# Plan de trabajo ICT 3.0

> **Plan maestro vigente: 2026-12-09.** La Fase 0 ya fue realizada y no se repite. Este archivo es la hoja de ruta única para la integración, validación y operación del sistema.

## Objetivo

Consolidar ICT 3.0 como un sistema local de observación reproducible: recibir datos de sus proveedores aprobados, analizar estructura únicamente en D1/H4/H1/M15, publicar cortes verificables y medir la estrategia con replay causal. El sistema permanece en `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`.

## Decisiones cerradas

- Universo: 33 instrumentos. MetaTrader 5 aporta 31; Dukascopy aporta Brent y WTI.
- La selección de proveedor para Brent/WTI está resuelta. No investigar símbolos equivalentes ni volver a comparar proveedores. La integración operativa en vivo de Dukascopy se valida por separado.
- El archivo local de dos años ya existe en `datasets/ict3_history_2y_2024-12-09_2026-12-09/` (132 series, 3.284 CSV, 2.143.909 filas). Reutilizarlo; no descargar ni recrear el histórico.
- Temporalidades autorizadas para ICT 3.0: D1, H4, H1 y M15. M5/M1 no deben participar en análisis, confirmación, seguimiento ni replay.
- Solo lecturas desde la cuenta DEMO autorizada y verificada. Cero órdenes, también en DEMO.
- Ejecución local en Windows; sin Codex Cloud, GitHub Actions ni Hermes. No publicar cambios a GitHub sin verificar primero sus triggers.

## Estado de ejecución

| Módulo | Estado | Salida requerida |
| --- | --- | --- |
| 1. Infraestructura del servidor | **PARCIAL / BLOQUEADO operacionalmente** | Inspección actual: 8766 cerrado, registros PID obsoletos, tareas ICT3 habilitadas; `ICT3_Server_Supervisor` terminó con 1 y `ICT3_Weekend_Reconcile` con 0. El log indica recuperación fallida sin respuesta HTTP de salud (`None`). El preflight sin efectos `-CheckOnly` ahora devuelve `Normal`; aún no se validaron ACL ni arranque. No activar ni cambiar tareas/ACL. |
| 2. Publicación de sesiones | **IMPLEMENTADO / VERIFICADO offline; proveedor Dukascopy parcial** | Prueba real de solo lectura: ambos símbolos entregan H4/H1/M15 y el motor produce D1/H4/H1/M15 usando archivo hash-verificado al corte. Dukascopy devuelve D1 vacío mientras el día UTC sigue abierto; se usa historial cerrado más marcador temporal sin precios y se informa `PARTIAL`. Falta una captura de sesión controlada MT5/Dukascopy y promoción; no activar tareas aún. |
| 3. Motor ICT y radar | **IMPLEMENTADO / VERIFICADO (offline)** | Radar/FVG/causalidad M15 y cuatro gráficos OHLC D1/H4/H1/M15 integrados; suites focales pasan. La operación real del servidor y el flujo proveedor→informe siguen pendientes. |
| 4. Certificación histórica | **PARCIAL** | Verificador offline da integridad PASS (3.284 archivos, 2.143.909 filas); cobertura PARTIAL y elegibilidad de replay INELIGIBLE por dos velas H4 abiertas. Offset histórico MT5/calendario y atribución original de Dukascopy sin verificar. |
| 5. Investigación y simulación | **BLOQUEADO POR DATOS** | No iniciar métricas ni calibración hasta resolver offset/calendario y cobertura; preservar replay causal, OOS y denominadores. No afirmar rentabilidad. |
| 6. Integración y versión final | **VERIFICADA OFFLINE / NO OPERACIONAL** | Suite integral: 409 aprobadas, 1 omitida y una advertencia heredada de Pandas4. La certificación operacional sigue abierta por M1 (servidor y tareas) y M2 (captura controlada y promoción); el módulo histórico permanece parcial. |

## Módulo 1 — Integración y reparación del servidor local

Recuperar selectivamente `fix/ict3-server-lifecycle` (`c70e65b`) y completar su integración. El código de supervisor, salud, recuperación, ciclo semanal, acceso directo y aislamiento de runtime está en el checkout local; la rama aislada `codex/module1-server-lifecycle-20261209` contiene `6642845`, `0ddf86a` y `a0a5cdc`. Se creó `codex/rollback-module1-20261209` como referencia de reversión al `main` local `28d16fd` previo a la integración. El runtime se separó de `data/` y conserva lectura de estado/clave heredados; no se borraron registros previos.

**Evidencia vigente:** el acceso directo existente apunta a `pythonw.exe` y `tools/ict3_open_app.py`; Python 3.12.16, MetaTrader5 5.0.6231, pandas 3.1.1, pytest 8.3.5 e ICT2 `f453bf2a9d35997cec774048a7ead25237399ac9` coinciden con las fijaciones. La verificación local confirmó que la configuración coincide con una cuenta DEMO. Se añadieron guardas que rechazan otras modalidades de cuenta y que no consideran listo un servidor degradado.

**Bloqueo operativo:** el puerto 8766 no está escuchando. Se aisló el estado nuevo en `runtime/ict3-server-lifecycle`, conservando `data/server-lifecycle` sin cambios. En el arranque real la sesión permitió crear/escribir en carpetas nuevas, pero denegó la protección ACL que exige el supervisor: `icacls.exe /inheritance:r /grant:r` devolvió `Acceso denegado`; la ACL heredada contiene dos SID no resueltos con permiso `Modify`. También se denegó crear archivos dentro de una carpeta con ACL explícita segura. No se relajaron permisos ni se almacenó una clave nueva bajo una ACL no verificada. El servidor y el launcher no llegaron a arrancar. La consulta del Programador de tareas y su interfaz sigue bloqueada; no se puede afirmar que no haya duplicados ni verificar la reapertura.

**Revisión adicional 2026-12-09:** `server_lifecycle.py status` confirma `SUPERVISOR_OFFLINE`, puerto 8766 cerrado, PID almacenados obsoletos y canal de administración no disponible (`WinError 2`). Las dos tareas siguen habilitadas; la lectura actual informa `LastTaskResult=1` para `ICT3_Server_Supervisor` y `0` para `ICT3_Weekend_Reconcile`. El log del supervisor registra una recuperación sin respuesta de salud HTTP (`None`). La revalidación posterior de `tools/ict3_windows_startup_gate.ps1 -Mode Supervisor -CheckOnly` devolvió `Normal` y código 0 bajo la política efectiva `RemoteSigned`; es solo una decisión de horario y no certifica ACL, cuenta MT5 ni arranque. No se usó `-ExecutionPolicy Bypass`, no se cambió ninguna tarea y no se arrancó el servidor.

**Pruebas disponibles:** tras mover el runtime, la batería focal ejecutada tanto en la rama aislada como en el checkout local reportó **50 PASS, 5 SKIP**; compilación Python y `git diff --check` pasaron. Las pruebas omitidas requieren sesión/IPC Windows autorizada. La batería amplia anterior reportó 55 PASS, 7 SKIP y 2 FAIL por `WinError 5`; la suite integral no terminó por temporales inaccesibles y una aserción previa del catálogo que espera `GER30`. El bloqueo de ACL impide completar prueba de launcher, recuperación, rollback y puerto en operación. No declarar el módulo operacional.

**Criterios de cierre:** una instancia saludable en 8766 con revisión y ejecutable correctos; launcher que reutiliza una instancia y maximiza la ventana; recuperación/rollback observados; tareas instaladas sin duplicados; cierre viernes 15:00 y reapertura lunes 00:00 America/Guayaquil confirmados; pruebas aprobadas o bloqueos del sistema aislados con evidencia; cero órdenes.

## Módulo 2 — Automatización de Londres y Nueva York

**Estado actual: IMPLEMENTADO / VERIFICADO offline.** Commit `77e7cf8` unifica
los pipelines, `8e061f0` añade el lector de sesión y `c7d9fcf` cablea la serie
hash-verificada con el lector al motor ICT fijado para producir D1/H4/H1/M15,
procedencia UTC, frescura por marco y apertura M15. La suite consolidada de
Londres/NY/histórico pasa 112 pruebas; las nuevas pruebas simulan proveedor y
captura sin red. Una comprobación puntual del motor real con el archivo
existente generó los cuatro marcos habilitados, sin órdenes ni sesión en vivo.
Falta verificar una captura local real con el proveedor, cortes, promoción y
publicación; no activar tareas hasta observarlos y certificar la cobertura.

Unificar publicaciones de Londres y NY a apertura +15 minutos, usando zona IANA y reportando hora Ecuador. Integrar los 31 símbolos MT5 y los dos activos aprobados de Dukascopy con frescura y procedencia específicas por proveedor. Validar vela cerrada, corte, cobertura solicitada, hashes SHA-256, idempotencia y promoción atómica. Diferenciar `PASS/FAIL` técnico de cobertura `FULL/PARTIAL`; nunca llamar actual a un `latest` viejo. Probar ambos cortes de forma controlada antes de activar recurrencias.

## Módulo 3 — Motor ICT y radar

**Estado actual: IMPLEMENTADO y VERIFICADO offline.** Commit `642c5fe` integra
radar/FVG/continuidad M15; `ed976a9` añade cuatro gráficos OHLC genuinos y
separados D1/H4/H1/M15. Verificación focal: 35 passed, 1 skipped en enlace
causal, continuidad, M15-only e interfaz; otras pruebas de panel/chart: 7
passed; `node --check app.js` y `multi_chart.js` pasaron. La suite legada
`test_ict3_m15_lifecycle.py` tiene diez expectativas antiguas incompatibles
con la API/semántica consolidada y debe reconciliarse, sin rebajar las pruebas
de causalidad y continuidad que sí pasan. No es certificación operativa.

Mantener el descubrimiento dinámico sin selección de oportunidades codificada; la watchlist es salida, no filtro de descubrimiento. Validar BOS, CHOCH, FVG, OB, PDH/PDL, liquidez, retest e invalidación con datos cerrados y sin mirar el futuro. El radar, contexto FVG, restricciones M15 y cuatro gráficos genuinos por instrumento están integrados; conciliar el conjunto de pruebas legado antes del cierre. Cero oportunidades es un resultado válido.

## Módulo 4 — Certificación de datos

**Estado actual: PARCIAL.** El verificador offline pasó; manifiesto actual
`caaf8ea7cc9af4aa42524d0c25d79311c260b2dd846c56147e8611b2f105f601`, 3.284
archivos/particiones y 2.143.909 filas. Integridad `PASS`, cobertura
`PARTIAL`, replay `INELIGIBLE`: hay dos velas H4 Dukascopy abiertas en el corte.
No se alteró el histórico crudo ni se volvió a descargar. Continúan sin
verificar el offset/calendario histórico de MT5 y la procedencia original de
Dukascopy.

No volver a bajar el histórico. Mantener separadas las procedencias MetaTrader 5 y Dukascopy y preservar los datos crudos. Resolver semántica temporal y offset histórico, calendario, huecos inesperados, atribución de proveedor, normalización del manifiesto, elegibilidad de vela cerrada y restauración offline determinista. Entregar inventario aceptado, rechazado y no verificado; no fabricar velas.

## Módulo 5 — Investigación cuantitativa y replay

Comenzar cuando estén satisfechas la certificación de datos y las reglas causales. Medir motivos de rechazo y estados de espera; distinguir guardas de seguridad obligatorias de criterios ajustables. Comparar un perfil conservador y uno adaptativo cambiando una variable por vez. Usar calibración cronológica, OOS y walk-forward; reportar denominadores, esperanza, acierto, profit factor, drawdown y sensibilidad solo cuando la muestra lo permita. Mantener la simulación fuera del motor de observación y no autorizar ejecución.

## Módulo 6 — Integración y release

Ejecutar suites pertinentes de pytest/unittest, compilación Python y sintaxis JS, contratos HTTP/UI, supervisor/IPC, scheduler, recuperación, proveedores, snapshots/manifiestos, replay causal, M15-only y pruebas negativas de órdenes. Verificar el flujo completo desde proveedor hasta informe. Conservar el contenido útil de las ramas; no borrar ni forzar ramas. Mantener `docs/ict3/` como directorio canónico del plan y registrar cada cierre en bitácora, grafo fuente y Engram.

## Protocolo de cierre

Por módulo, registrar estado (`IMPLEMENTED`, `VERIFIED`, `OPERATIONAL`, `PARTIAL` o `BLOCKED`), archivos y commits, comandos y resultados de pruebas, evidencia operacional, bloqueos y siguiente módulo elegible. La existencia de código no equivale a operación certificada. Una sesión futura recurrente requiere una ejecución real observada; no se simula.
