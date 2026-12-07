# Bitácora IA — SMC 3.0

Registrar una entrada al completar o bloquear cada tarea que lea o cambie el proyecto. Fechas y horas en America/Guayaquil.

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
