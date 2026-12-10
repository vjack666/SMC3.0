## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.

Rules:
- Run Graphify from this project using `.venv/Scripts/graphify.exe`. Start codebase questions with `query "<question>" --budget 500` when the local graph is available. Use `path`, `explain` and `section` to narrow results before checking the source.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying source or project documentation, run `.venv/Scripts/graphify.exe update .` for a local refresh. Keep graph output local and retain the source allowlist in `.graphifyignore`.

## Autoridad documental ICT 3.0

Lee `docs/ict3/00_PLAN_TRABAJO_ICT3.md` como única cola vigente, `docs/ict3/MASTER_SPEC.md` como autoridad técnica, `IMPLEMENTATION_STATUS.md` y la bitácora del mismo directorio. No ejecutar documentos HISTORICAL/SUPERSEDED, no duplicar tareas ni reactivar Hermes. ChatGPT coordina y audita; Codex/agentes locales ejecutan tareas autorizadas. D1/H4/H1/M15, MT5, OBSERVE_ONLY_NO_ORDER y entry_authorized=false. Solo marcar completado el alcance que tenga evidencia de revisión y prueba.

## Contrato obligatorio de memoria para agentes

Antes de trabajar, lee `docs/CONTRATO_MEMORIA_IA.md` y
`docs/AI_MEMORY_GRAPH.md`, y busca contexto previo del proyecto en Engram Cloud
cuando esté disponible. Al cerrar, registra evidencia, cambios, bloqueos y el
siguiente paso en `docs/ict3/BITACORA_IA.md`, actualiza las relaciones de
`docs/AI_MEMORY_GRAPH.md` y guarda un handoff breve en Engram.

Engram y Graphify son índices de contexto: el código, los tests, los datasets y
los registros observables siguen siendo la evidencia del estado actual. Si
alguna escritura obligatoria no está disponible, registra `PARTIAL` o
`BLOCKED`; no declares la tarea completa.
