# Grafo de memoria compartida y trazabilidad IA

Este archivo es el grafo fuente compacto para el contrato de colaboración. Graphify debe indexarlo cuando su ejecutable esté permitido por Windows.

```mermaid
flowchart LR
  AI["Codex · VS Code · Hermes · otras IAs"]
  Rules["AGENTS.md + CONTRATO_MEMORIA_IA.md"]
  Cloud["Engram Cloud\núnica memoria activa"]
  Local["~/.engram/engram.db\nlocal preservada e inactiva"]
  Source["AI_MEMORY_GRAPH.md\ngrafo fuente"]
  Graphify["graphify-out/graph.json\níndice generado local"]
  Log["docs/ict3/BITACORA_IA.md"]
  Evidence["Código · configuración · pruebas · registros"]
  MT5PythonWatch["Monitor semanal MT5/Python\ncompatibilidad · arranque · exportación"]
  WeeklyICT3Report["Bitácora semanal ICT 3.0\nIMPLEMENTADO · VALIDADO · OPERATIVO"]

  AI -->|lee instrucciones| Rules
  AI -->|busca contexto al iniciar| Cloud
  AI -->|consulta cuando el binario está permitido| Graphify
  AI -->|verifica afirmaciones contra| Evidence
  AI -->|añade handoff al cerrar| Cloud
  AI -->|registra objetivo, estado y evidencia| Log
  AI -->|actualiza relaciones| Source
  AI -->|revisa novedades oficiales sin cambiar configuración| MT5PythonWatch
  MT5PythonWatch -->|deja seguimiento en| Log
  AI -->|prepara cada viernes con evidencia del proyecto| WeeklyICT3Report
  WeeklyICT3Report -->|cita commits, pruebas y registros existentes| Evidence
  WeeklyICT3Report -->|añade cierre sin alterar las fuentes de trabajo| Log
  Source -->|graphify update cuando esté permitido| Graphify
  Local -.->|sin copia ni sincronización| Cloud
```

## Nodos y relaciones vigentes

| Nodo | Propósito | Relaciones |
|---|---|---|
| `AI-AGENTS` | Cualquier agente que lea o cambie SMC 3.0. | Sigue `AGENTS.md`; busca y guarda en `ENGRAM-CLOUD`; actualiza `AI-GRAPH-SOURCE` y `AI-LOG`. |
| `ENGRAM-CLOUD` | Única memoria compartida activa, por MCP HTTP y OAuth. | Fuente de contexto y handoffs entre Codex, VS Code, Hermes y clientes MCP compatibles. |
| `ENGRAM-LOCAL` | Base local antigua preservada. | Sin uso ni espejo: el ejecutable sin firma fue bloqueado por App Control (evento 3077). |
| `AI-GRAPH-SOURCE` | Este documento, mantenido por tarea. | Fuente de relaciones; Graphify lo indexa cuando pueda ejecutarse la herramienta. |
| `GRAPHIFY-LOCAL` | `graphify-out/graph.json`, mapa local regenerable. | Se consulta y actualiza con Graphify; regenerado el 2026-12-07 tras el cierre de la bitácora semanal: 1.202 nodos, 2.971 aristas y 70 comunidades. |
| `AI-LOG` | Bitácora de tareas IA en `docs/ict3/BITACORA_IA.md`. | Registra estado, cambios, comprobaciones, bloqueos y siguiente paso. |
| `PROJECT-EVIDENCE` | Código y registros actuales del proyecto. | Autoridad para comportamiento y resultados; memoria y grafos solo orientan la búsqueda. |
| `M15-ONLY-PROFILE` | Política vigente de lectura y contrato ICT3. | Solo D1/H4/H1/M15; M1/M5 se rechazan antes de MT5 y no existen campos, cargas, herramientas, documentación ni reportes activos para esas temporalidades. |
| `MT5-PYTHON-WEEKLY-MONITOR` | Revisión semanal de novedades oficiales que puedan afectar ICT 3.0 en Windows. | Contrasta MetaTrader 5, integración Python de MQL5, Python.org y wheels de MetaTrader5; entrega riesgos y pruebas sugeridas sin cambiar ajustes. |
| `WEEKLY-ICT3-REPORT` | Informe semanal de objetivos completados, programado los viernes a las 15:00 America/Guayaquil. | Crea un archivo fechado en `docs/ict3/bitacoras_semanales/`; separa implementación, validación y operación; cita commits, pruebas y evidencias; preserva los registros fuente y enumera pendientes. |
| `TASK-QUEUE` | Lista de pendientes vigentes a partir del contraste Engram + grafo + bitácora. | Prioriza cobertura real OOS; Hermes queda deshabilitado y no bloquea el trabajo con GPT/Codex y VS Code. |

## Criterio de frescura

El grafo fuente está actualizado hasta la fecha de la última entrada de la bitácora. El índice generado debe señalarse como pendiente mientras no se pueda ejecutar Graphify. No presentar un grafo generado antiguo como actualizado.

## Tareas por hacer verificadas el 2026-12-07

1. `DONE` — Regenerado `graphify-out/graph.json` tras comprobar que Graphify volvía a funcionar; el índice quedó en 1.494 nodos, 3.805 aristas y 77 comunidades.
2. `DONE` — Codex completó OAuth y verificó `whoami`, búsqueda y guardado en la organización Engram `v_jack666` (mensaje `msg_eDjWgNO4i60kW3hAb_98q`). VS Code ya estaba verificado en la misma organización.
3. `DEFERRED` — Hermes queda deshabilitado por decisión operativa actual. No reanudar su validación hasta que el usuario lo solicite.
4. `DONE` — Migración a perfil D1/H4/H1/M15 exclusivo: endpoint, contrato, UI, OOS, herramientas, pruebas y documentación rechazan temporalidades inferiores; se retiraron 1.523 reportes que contenían datos o campos inferiores.
5. **SIGUIENTE TAREA DE TRADING** — sustituir `REAL_COVERAGE_PENDING` en el protocolo OOS por un inventario de datos reales reproducible: 26 pares y cuatro índices cuando corresponda, conservando fuentes, cierres, velas, huecos y exclusiones.
6. Ejecutar replay/observación causal sobre esa cobertura, separar calibración y evaluación, verificar `prefix_to_t == full_series_at_t` y reportar estados sin fills, P&L, lotaje ni curva de capital. Cualquier temporalidad fuera del perfil debe rechazarse, no tratarse como corroboración o fallback.
7. Inspeccionar el repositorio real antes de reorganizar ICT 3.0, en especial cualquier carpeta `herramientas/`; no mover rutas ni crear sustitutos sin revisar dependencias y ejecutar pruebas.
8. Añadir otros pares a `Pares seleccionados` solo con una selección explícita respaldada por evidencia vigente.

## Relaciones de seguimiento de trading

```mermaid
flowchart LR
  TradingSpace["Space Seguimiento de trading"]
  DailyPage["Page Seguimiento diario y contexto macroeconómico"]
  SelectedPairs["Page Pares seleccionados\nEUR/USD · informes DD-MM-AAAA"]
  EURUSDPage["Subpágina EUR/USD\nICT 3.0 · mínimo M15"]
  TradingSpace -->|contiene| DailyPage
  TradingSpace -->|contiene| SelectedPairs
  SelectedPairs -->|incluye únicamente| EURUSDPage
  SelectedPairs -->|usa como referencia| DailyPage
  EURUSDPage -->|cita contexto y escenario| DailyPage
```

| Nodo | Propósito | Relaciones |
|---|---|---|
| `SELECTED-PAIRS-PAGE` | Space Page `page_d32be7259d888191948b65f41271eb3b`. | Incluye únicamente EUR/USD, fecha `DD-MM-AAAA` y secuencia D1 → H4 → H1 → M15; el escenario del 07-12-2026 sigue condicional. |
| `EURUSD-REPORT-PAGE` | Subpágina `page_bc3b514a89508191833fb012651e37be`. | Informe fechado con fuente y limitaciones; sin cotización actual ni ejecución inventada. |
