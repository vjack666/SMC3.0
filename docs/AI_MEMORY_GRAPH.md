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

  AI -->|lee instrucciones| Rules
  AI -->|busca contexto al iniciar| Cloud
  AI -->|consulta cuando el binario está permitido| Graphify
  AI -->|verifica afirmaciones contra| Evidence
  AI -->|añade handoff al cerrar| Cloud
  AI -->|registra objetivo, estado y evidencia| Log
  AI -->|actualiza relaciones| Source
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
| `GRAPHIFY-LOCAL` | `graphify-out/graph.json`, mapa local regenerable. | Se consulta y actualiza con Graphify; la invocación fue bloqueada por App Control el 2026-12-07. |
| `AI-LOG` | Bitácora de tareas IA en `docs/ict3/BITACORA_IA.md`. | Registra estado, cambios, comprobaciones, bloqueos y siguiente paso. |
| `PROJECT-EVIDENCE` | Código y registros actuales del proyecto. | Autoridad para comportamiento y resultados; memoria y grafos solo orientan la búsqueda. |

## Criterio de frescura

El grafo fuente está actualizado hasta la fecha de la última entrada de la bitácora. El índice generado debe señalarse como pendiente mientras no se pueda ejecutar Graphify. No presentar un grafo generado antiguo como actualizado.
