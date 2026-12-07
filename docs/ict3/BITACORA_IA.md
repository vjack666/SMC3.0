# Bitácora IA — SMC 3.0

Registrar una entrada al completar o bloquear cada tarea que lea o cambie el proyecto. Fechas y horas en America/Guayaquil.

## 2026-12-07 — Priorización de tareas Engram + grafo

- **Objetivo:** ubicar la lista de tareas pendientes y determinar la siguiente acción con Engram Cloud, el grafo y la bitácora.
- **Estado:** `COMPLETE_WITH_PENDING_ACTIONS`.
- **Evidencia:** Engram respondió mediante OAuth para la organización `v_jack666`; el ejecutable `.venv/Scripts/graphify.exe` pudo consultar el grafo, pero `graphify-out/graph.json` tenía fecha 2026-12-05 y era anterior a los cambios del grafo fuente del 2026-12-07.
- **Backlog verificado:** (1) `DONE` — índice Graphify regenerado con 1.494 nodos, 3.805 aristas y 77 comunidades; (2) `DONE` — Codex completó OAuth y verificó la organización `v_jack666`, 5 resultados de búsqueda y la escritura `msg_eDjWgNO4i60kW3hAb_98q`; (3) `PARTIAL` — Hermes conectó por OAuth y descubrió 8 herramientas, pero no pudo ejecutar la prueba funcional porque el modelo configurado no tiene créditos; (4) inspeccionar y, solo con evidencia, reorganizar `herramientas/` en ICT 3.0; (5) añadir otros pares únicamente con selección explícita y sustentada.
- **Conclusión:** VS Code y Codex verifican el mismo Engram Cloud. Hermes conserva un MCP operativo pero requiere créditos de modelo o un modelo disponible para completar la prueba funcional. El siguiente trabajo funcional es inspeccionar la estructura de ICT 3.0 antes de cualquier reorganización.
- **Limitaciones:** no se modificó código operativo ni se validaron datos MT5. La identidad y la escritura funcional de Hermes no pudieron comprobarse en este turno.
- **Publicación:** commit `7fb9ab3` publicado en `origin/ict3-ny-read-test-20261127`; la rama quedó sincronizada (`HEAD...@{u}: 0 0`).
- **Siguiente paso:** habilitar créditos/modelo para Hermes y ejecutar allí `whoami`, búsqueda y guardado; después retomar la inspección de `herramientas/`.

## 2026-12-07 — Siguiente mejora del sistema de trading

- **Objetivo:** determinar la siguiente mejora funcional mediante Engram, Graphify, el protocolo OOS y la situación vigente de clientes.
- **Estado:** `NEXT_TASK_DEFINED`.
- **Contexto operativo:** GPT se usa en la app y en VS Code; Hermes queda deshabilitado por el momento. No se priorizarán trabajos para reactivarlo ni se tratará como bloqueo del sistema.
- **Evidencia:** `ict3_oos.py` conserva `REAL_COVERAGE_PENDING`; `FASE_07_VALIDACION_OOS.md` exige inventario por activo/marco, cobertura común, separación calibración/evaluación, invariancia por prefijo y reporte de exclusiones. El protocolo supera las pruebas sintéticas, pero no demuestra cobertura real.
- **Siguiente tarea:** construir y verificar un inventario OOS con velas reales y fuente declarada para el universo configurado, incluyendo 26 pares y cuatro índices cuando corresponda. D1/H4/H1/M15 es el único perfil soportado. Cada símbolo/marco debe registrar alias, fuente, primer/último cierre, cantidad, huecos y motivo de exclusión.
- **Regla de perfil:** cualquier temporalidad no soportada se rechaza antes de leer MT5. No existe una carga de confirmación, corroboración ni fallback inferior a M15.
- **Criterios de aceptación:** dataset reproducible y sin credenciales; partición cronológica sin solape; replay causal; `prefix_to_t == full_series_at_t`; denominadores visibles por símbolo y estado; sin fills, lotaje, P&L ni curva de capital; ninguna ausencia convertida en cobertura inventada.
- **No hacer todavía:** añadir reglas de entrada o cambiar umbrales. Primero hay que conocer la cobertura y validación real del motor actual.
- **Siguiente paso posterior:** cerrar cobertura OOS real antes de inspeccionar/reorganizar `herramientas/` o ampliar pares seleccionados.

## 2026-12-07 — Migración a perfil M15 exclusivo

- **Objetivo:** cerrar hallazgos de revisión de la retirada de temporalidades inferiores.
- **Estado:** `COMPLETE`.
- **Cambios vigentes:** el productor usa únicamente D1/H4/H1/M15; el contrato y OOS rechazan perfiles inferiores y claves desconocidas; se retiraron adaptadores, módulos, herramientas y documentación que requerían temporalidades menores; las referencias activas quedaron actualizadas.
- **Artefactos:** se eliminaron 1.523 reportes versionados que contenían campos o datos de temporalidades inferiores, conservando los reportes que no dependen de ellas.
- **Comprobación:** suite raíz 192 PASS, 3 skipped; suite London 76 PASS; OOS 19 PASS; 83 pruebas focalizadas PASS; 31 Python existentes compilan en memoria. Las únicas referencias literales restantes están en pruebas negativas que prueban rechazo de temporalidades inferiores.
- **Límite verificado:** M1/M5 no se leen ni viajan al contrato; cualquier solicitud inferior falla antes de `read_bars`. El checkout vendorizado e ignorado de ICT2 conserva capacidades internas genéricas, pero el adaptador SMC3.0 nunca le entrega datos inferiores.
- **Grafo:** Graphify regenerado con 1.200 nodos, 2.969 aristas y 77 comunidades; incorpora `M15-ONLY-PROFILE`.
- **Publicación:** commit `f131248` publicado en `origin/ict3-ny-read-test-20261127`; la rama quedó sincronizada (`0/0`).
- **Siguiente paso:** mantener la cobertura real OOS dentro del perfil D1/H4/H1/M15.

## 2026-12-07 — Memoria Engram única y contrato entre agentes

- **Objetivo:** resolver la divergencia entre Engram local y nube, y fijar una rutina común para Codex, VS Code, Hermes y otros agentes.
- **Estado:** `PARTIAL_OAUTH_PENDING`.
- **Diagnóstico:** la cuenta actual de Windows tiene control total NTFS sobre `~/.engram/engram.db`; el ejecutable local no está firmado y Windows Code Integrity/App Control registra el bloqueo 3077 por nivel de firma. La base local examinada no contiene sesiones ni observaciones y no registra actividad de sincronización. La configuración anterior de Hermes y Copilot apuntaba al binario local; no al Engram Cloud.
- **Decisión:** usar Engram Cloud (`https://mcp.getengram.app/mcp`) como única memoria activa, con OAuth individual por cliente. Dejar la base local preservada e inactiva; no copiar bases ni bajar la política de seguridad de Windows.
- **Cambios de proyecto:** creados `docs/CONTRATO_MEMORIA_IA.md`, `docs/AI_MEMORY_GRAPH.md` y esta bitácora; `AGENTS.md` ahora exige consulta/actualización de Engram, grafo y bitácora; `.graphifyignore` permite estos tres documentos y `AGENTS.md` en la lista selectiva.
- **Configuración realizada:** reemplazadas las entradas locales de Engram por MCP HTTP/OAuth en Hermes, VS Code Copilot y Codex. Hermes reconoció el servidor remoto y sus siete herramientas al listar la configuración. Autorización y `whoami` de cada cliente aún requieren verificación independiente.
- **Grafo:** actualizado el grafo fuente `docs/AI_MEMORY_GRAPH.md`. La consulta Graphify fue bloqueada por App Control desde esta sesión; `graphify-out/graph.json` no se regeneró y queda pendiente.
- **Comprobaciones realizadas:** lectura de ACL, esquema/conteos SQLite, `sync_state`, configuraciones MCP y registros Code Integrity. No se modificó la política de Windows ni la base local.
- **Siguiente paso:** completar OAuth en cada cliente y confirmar con `whoami` que todos usan la misma cuenta Engram; luego verificar una búsqueda y un guardado, y volver a Graphify cuando Windows permita su ejecución. Esta entrada y el handoff de Engram registran la autorización aún pendiente.

## 2026-12-07 — Pares seleccionados en Seguimiento de trading

- **Objetivo:** crear una página índice con una subpágina por par seleccionado y una plantilla de informe reutilizable para ICT 3.0.
- **Estado:** `COMPLETE_GRAPHIFY_PENDING`.
- **Contexto:** consultados Engram Cloud (identidad v_jack666), el grafo del proyecto y la página `Seguimiento diario de trading y contexto macroeconómico`. El informe del 07-12-2026 identifica EUR/USD como prioridad Forex 1, en observación y sin disparo verificado. La solicitud reciente de estrategia ICT 3.0 identifica EUR/USD y la secuencia D1 → H4 → H1 → M15.
- **Cambios:** creados el Space Page `page_d32be7259d888191948b65f41271eb3b` y su subpágina `page_bc3b514a89508191833fb012651e37be`. La subpágina conserva el informe `07-12-2026` enlazado a su fuente. La plantilla cubre contexto macroeconómico, estructura, liquidez, escenarios, invalidaciones y seguimiento, con M15 como mínimo. No se promovieron los demás cruces de vigilancia a selección.
- **Comprobación:** lectura posterior de la página índice y del informe; la lista de subpáginas devuelve solo EUR/USD. El escenario permanece condicional; la referencia de 1,08010 se identifica como dato BCE del 4 de diciembre, no como cotización actual. No se añadieron resultados de operaciones.
- **Limitaciones:** no hay OHLC actual del bróker ni cierre, entrada, R:R o ejecución verificados para el escenario. La regeneración de `graphify-out/` queda pendiente por el bloqueo de App Control ya registrado para esta sesión. No se ejecutaron pruebas, pues la tarea fue documental.
- **Siguiente paso:** regenerar Graphify cuando Windows permita el binario firmado. Añadir otro par solo cuando exista una selección explícita respaldada.

## 2026-12-07 — Monitor semanal de compatibilidad MT5 y Python

- **Objetivo:** vigilar novedades oficiales de MetaTrader 5 y Python que puedan afectar compatibilidad, arranque automático y exportación de datos de ICT 3.0 en Windows.
- **Estado:** `COMPLETE_GRAPHIFY_PENDING`.
- **Automatización:** heartbeat activo en este chat, lunes 08:00 America/Guayaquil, id `81b48c84-22ab-49d9-bedd-b8718cb5fd34`. El informe incluye cambios, riesgos, pruebas preventivas propuestas y enlaces oficiales; las pruebas no se ejecutan.
- **Revisión inicial:** MetaTrader 5 Build 6380 (3-dic-2026) amplía las herramientas MCP para iniciar/detener/registrar/eliminar servicios MQL5 y cambiar perfiles/gráficos; además, amplía `FileWrite` a binarios, añade lectura universal y corrige escrituras ANSI/CSV. El repositorio no contiene fuentes `.mq5`/`.mqh`, por lo que el cambio de `FileWrite` tiene bajo impacto directo en el flujo ICT3 actual, pero conviene probarlo si entra un exportador MQL5. Python 3.15.2 (25-oct-2026) es la versión estable más reciente; Python 3.12.16 es la última de la rama fijada. Desde Python 3.14 el lanzador clásico de Windows está obsoleto y el Install Manager puede cambiar la resolución de runtimes/alias. PyPI muestra MetaTrader5 5.0.6231 como versión publicada más reciente: hay wheels Windows para CPython 3.12 y 3.14, pero no aparece wheel CPython 3.15; actualizar ICT3 a 3.15 puede impedir instalar ese paquete binario.
- **Contraste del proyecto:** `repro/RUNBOOK.md` fija Python 3.12.14, MetaTrader5 5.0.6231 y pandas 3.1.1; `requirements.txt` conserva esas dependencias y `server_lifecycle.py` invoca `.venv/Scripts/python.exe` de forma explícita. El riesgo del lanzador global es menor para el supervisor actual y el pin 3.12 evita la ausencia observada de wheel 3.15. Recomendar una prueba aislada de importación/API de solo lectura y arranque tras inicio/reinicio al evaluar 3.12.16; para 3.15, esperar un wheel compatible y validar la exportación comparando filas, timestamps, columnas, codificación y delimitador. Si se introduce exportación MQL5, añadir round-trip CSV/binario.
- **Cambios locales:** actualizada la relación de seguimiento en `docs/AI_MEMORY_GRAPH.md` y esta bitácora; no se cambió configuración, código, tareas de Windows, terminal ni entorno Python.
- **Limitaciones:** no se ejecutaron pruebas ni se conectó a MT5. La consulta/regeneración Graphify queda pendiente por el bloqueo de App Control ya documentado; no se intentó eludirlo.
- **Siguiente paso:** revisar semanalmente las fuentes oficiales, comparar con esta línea base y recomendar pruebas sin ejecutarlas.

## 2026-12-07 — Bitácora semanal de objetivos ICT 3.0

- **Objetivo:** programar un resumen semanal de objetivos completados con evidencia del repositorio y del registro de trabajo, preservando las fuentes originales.
- **Estado:** `SCHEDULED`.
- **Automatización:** activa en este chat, cada viernes a las 15:00 (America/Guayaquil), id `c7d3ad86-a27a-46a3-bcb4-82794aef5e03`.
- **Salida prevista:** un archivo nuevo por fecha en `docs/ict3/bitacoras_semanales/ICT3_bitacora_YYYY-MM-DD.md`; cada informe separa `IMPLEMENTADO`, `VALIDADO` y `OPERATIVO`, cita commits, pruebas existentes y evidencias, y enumera verificaciones pendientes.
- **Fuentes y límites:** la automatización contrasta `git log`, `docs/ict3/BITACORA_IA.md`, `docs/ict3/COLA_TECNICA_CONTINUA.md`, planes y evidencias del propio SMC3.0. No ejecutará pruebas ni MT5, ni cambiará los registros de trabajo, código, resultados, commits o configuración. No consultará otros proyectos.
- **Comprobaciones:** Engram Cloud respondió como organización `v_jack666`; Graphify consultó el índice local (1.200 nodos) y lo regeneró tras los cambios de trazabilidad (1.202 nodos, 2.971 aristas, 70 comunidades); el checkout SMC3.0 estaba en `aef478c` al configurar la tarea. No se ejecutaron pruebas.
- **Siguiente paso:** primer informe programado para el viernes 2026-12-11.
