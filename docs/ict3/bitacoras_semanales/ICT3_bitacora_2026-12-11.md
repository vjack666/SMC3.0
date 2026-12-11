# Bitácora semanal de objetivos — ICT 3.0

**Corte:** 11 de diciembre de 2026, 15:00, America/Guayaquil  
**Periodo:** 4 de diciembre 15:00–11 de diciembre 15:00, primer corte semanal  
**Estado global:** PARCIAL. Hay cambios y validaciones acotadas; no se certifica operación recurrente integral.

## Alcance y fuentes

Solo se revisó el proyecto `SMC3.0`. El checkout observado está en la rama `report/bloqueos-gpt-20261209`, HEAD `28d16fd`; contiene numerosos cambios sin commit y archivos sin seguimiento. Por eso se distinguen los commits consolidados de los cambios locales y de las ramas de trabajo aisladas. No se atribuyen los cambios locales a un commit ni se consideran desplegados.

El registro `docs/ict3/COLA_TECNICA_CONTINUA.md` no existe en este checkout. Se usaron como registro vigente `docs/ict3/00_PLAN_TRABAJO_ICT3.md` y `docs/ict3/BITACORA_IA.md`, junto con el historial Git y los informes/manifiestos existentes. Graphify se consultó para navegación (1.217 nodos); no se tomó como prueba del estado actual. No se ejecutaron pruebas en esta revisión.

## Objetivos con evidencia

### Perfil ICT 3.0 limitado a D1/H4/H1/M15

- **IMPLEMENTADO:** `d6ed98d` aplica la autoridad M15 al flujo; `3932348` integra la consolidación PR #2. `cefc065` añade validación CI y `9d34da4` fija las dependencias de prueba.
- **VALIDADO:** en el checkout aislado de consolidación, el registro del 7-dic indica `pytest -q`: 222 aprobadas; `unittest discover -v`: 186 correctas; `compileall`, `node --check app.js` y `git diff --check`: PASS. Se registró una advertencia no fatal `Pandas4Warning`. Esta validación no acredita operación en vivo.
- **OPERATIVO:** no se infiere de las pruebas. El plan vigente mantiene `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`.

### Snapshot de Londres del 9-dic

- **IMPLEMENTADO:** `25ec6a3` registra recuperaciones parciales de Londres y Nueva York; `f18f0f5` añade el corte Londres +15 m del 9-dic (`london0815_20261209_1796804100_ba6b12adc7`); `28d16fd` actualiza `reports/ict3_london/latest.json` a ese corte.
- **VALIDADO:** `validation.json` marca PASS en 9/9 comprobaciones; `run_log.json` registra 37 invariantes aprobadas. Se contabilizaron 33 instrumentos solicitados, 31 exportados, 2 no disponibles y 0 obsoletos. El manifiesto cubre 190 archivos. El registro del 11-dic a las 14:14 informa que los punteros remotos seguían en Londres 9-dic (190 archivos) y Nueva York 1-dic (202 archivos).
- **OPERATIVO:** hay evidencia de un snapshot validado y un puntero vigente a ese corte; no hay evidencia de recurrencia exitosa esta semana. Las cuatro ejecuciones programadas del viernes fallaron (código 2), sin captura válida ni lectura canónica. Módulo 2 sigue `PARTIAL / NO CERTIFICADO`, con contador 0/10.

### Infraestructura y Módulo 1

- **IMPLEMENTADO:** el checkout contiene una recuperación acotada con circuito persistente fail-closed y un único intento de recuperación. Es trabajo local sin commit al corte.
- **VALIDADO:** el registro del 11-dic indica que la ejecución aislada de `pytest -q -p no:cacheprovider test_circuit_open_gate.py test_circuit_recovery_once.py test_weekly_recovery_entrypoint.py test_server_lifecycle.py test_supervisor_entry.py` terminó con 51 aprobadas y 2 omitidas; `git diff --check` también pasó. No equivale a recuperación real.
- **OPERATIVO:** hubo reinicio, recuperación supervisada y rollback controlados el 10-dic con health `HEALTHY`, MT5 conectado, catálogo 33, observe-only y cero posiciones/órdenes. Sin embargo, el 11-dic a las 14:53 el estado era `CIRCUIT_OPEN`, sin worker ni listener 8766, y el último health indicaba MT5 `UNAVAILABLE` (`MT5ConnectionError`). A las 15:00 la tarea terminó con resultado 0 y dejó `STOPPED / WEEKEND_SCHEDULED_SHUTDOWN`, pero el worker ya estaba ausente antes del límite; no se acredita drenaje de un worker activo. Módulo 1 continúa `PARTIAL`.

### Histórico y certificación B4

- **IMPLEMENTADO:** se generaron paquetes históricos versionados y una capacidad aislada de reconstrucción; no están desplegados en el flujo productivo.
- **VALIDADO:** el registro del 10-dic reporta 21 de 24 cortes históricos reconstruidos con validación PASS; 3 quedaron `UNRECOVERABLE / NO_SOURCE_DATA`. La integridad del archivo de 3.284 CSV y 2.143.909 filas pasó; la cobertura sigue `PARTIAL / REVIEW_REQUIRED`.
- **OPERATIVO:** no. B4 continúa parcial: faltan calendario histórico, clasificación de huecos y replay/restauración determinista aceptados. Los 16 huecos MT5 de índices siguen abiertos; datos Dukascopy de referencia no se usan para rellenarlos ni se etiquetan como MT5.

## Pruebas y comprobaciones ya registradas

| Evidencia | Resultado | Límite |
|---|---|---|
| Consolidación ICT3, checkout aislado, 7-dic | `pytest`: 222 PASS; `unittest`: 186 OK; compilación Python, sintaxis JS y diff check PASS | No acredita operación en vivo. |
| Snapshot Londres 9-dic | Validación 9/9; 37 invariantes; manifiesto 190 archivos | 2 de 33 instrumentos no disponibles; no demuestra recurrencia. |
| M1, checkout local, 11-dic | 51 PASS, 2 SKIP; `git diff --check` PASS | Pruebas aisladas; no demuestran recuperación ni ciclo real. |
| M2, ruta real de Scheduler | Preflight del pin ICT2 cargó 5 módulos; no inicializó MT5 ni capturó/publicó | Las cuatro tareas del viernes terminaron código 2; contador 0/10. |
| Tarea de fin de semana, 11-dic 15:00 | `ICT3_Weekend_Reconcile`: `LastTaskResult=0`; próximo disparo lunes 14-dic 00:00 | La parada fue programada con worker previamente ausente. |

## Verificaciones pendientes

1. **M1:** observar el disparo real del lunes 14-dic a las 00:00 Ecuador y verificar una instancia nueva saludable, revisión esperada, worker/listener/frontend, MT5 conectado, catálogo 33 y guardas sin autorización de entrada. El circuito abierto no se debe eludir.
2. **M2:** resolver el pin ICT2 en el runtime canónico y evaluar las capturas/lecturas programadas de Londres y Nueva York con manifiesto/hash remoto exacto. Exigir 10/10 sesiones completas; no dar crédito retroactivo al viernes.
3. **M2:** integrar y certificar el corte Nueva York y los proveedores autorizados Brent/WTI; el pipeline actual no entrega esas publicaciones de forma recurrente.
4. **Módulos 3–7:** el plan mantiene M3 y M5–M7 pendientes, y M4 parcial. Completar motor/radar, certificación histórica y replay causal, integración/release y adaptación de entorno antes de declarar cierre global.

## Evidencias del repositorio

- [Plan de trabajo ICT 3.0](C:/Users/v_jac/Desktop/MT5-POI-Compartido/SMC3.0/docs/ict3/00_PLAN_TRABAJO_ICT3.md)
- [Bitácora de IA](C:/Users/v_jac/Desktop/MT5-POI-Compartido/SMC3.0/docs/ict3/BITACORA_IA.md)
- [Snapshot Londres: validación](C:/Users/v_jac/Desktop/MT5-POI-Compartido/SMC3.0/reports/ict3_london/snapshots/2026-12-09/london_0815/validation.json)
- [Snapshot Londres: ejecución](C:/Users/v_jac/Desktop/MT5-POI-Compartido/SMC3.0/reports/ict3_london/snapshots/2026-12-09/london_0815/run_log.json)
- [Puntero Londres](C:/Users/v_jac/Desktop/MT5-POI-Compartido/SMC3.0/reports/ict3_london/latest.json)

**Siguiente corte:** viernes 18-dic-2026. Este informe es un archivo nuevo; no se modificaron el plan, los snapshots, los informes de pruebas ni los resultados originales.
