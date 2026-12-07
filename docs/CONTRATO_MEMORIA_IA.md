# Contrato de memoria y grafo para agentes

## Fuente única

- **Engram Cloud es la única memoria activa compartida** para SMC 3.0. URL MCP: `https://mcp.getengram.app/mcp`. Conectar cada cliente con OAuth; no guardar claves API, tokens ni contraseñas en el repositorio o en texto de consola.
- Verifica la identidad con `whoami` (o la herramienta equivalente) antes de guardar si la cuenta es incierta. Debe ser la misma organización de Engram que usan los demás agentes.
- Usa el prefijo de conversación `SMC3.0 —` y la etiqueta `smc3.0`. Busca por proyecto `SMC3.0`; guarda una nota breve al cerrar una tarea o al descubrir una decisión duradera.
- La base local `~/.engram/engram.db` queda preservada pero inactiva en esta PC. No copiarla, fusionarla ni tratarla como otra fuente. El 2026-12-07, la base examinada no tenía sesiones ni observaciones; sus marcas de sincronización estaban inactivas.

## Estado de Windows y configuración

El permiso NTFS del usuario sobre la carpeta y el archivo local es de control total. El ejecutable local `engram.exe` no tiene firma digital; el registro **Code Integrity 3077** confirmó que la política App Control de Windows bloqueó su ejecución por nivel de firma. No cambies ni eludas esa política, no ejecutes otra copia sin verificar y no vuelvas a configurar clientes para iniciar ese ejecutable. La ruta estable para este proyecto es el servidor HTTP remoto con OAuth, que no requiere iniciar el binario local.

Configuraciones globales preparadas en esta PC:

- Hermes: `C:\Users\v_jac\AppData\Local\hermes\config.yaml`, servidor `engram` por HTTP/OAuth.
- VS Code Copilot: `C:\Users\v_jac\.copilot\mcp-config.json`, servidor `engram` por HTTP/OAuth.
- Codex local: `C:\Users\v_jac\.codex\config.toml`, servidor `engram` por HTTP/OAuth.
- ChatGPT/Codex en esta aplicación ya usa la conexión de Engram Cloud.

Las tres configuraciones exponen `whoami`, `search`, `get_conversation`, `list_conversations`, `create_conversation`, `append_messages` y `memory_status`; no contienen claves ni tokens.

Cada cliente mantiene su autorización OAuth propia. La configuración no prueba que el usuario haya terminado la autorización; comprueba `whoami` y una búsqueda/guardado real antes de declarar conectado un cliente. No reutilices el antiguo MCP local `--project ict2.0` para SMC 3.0.

## Inicio de una tarea

1. Lee este contrato y `docs/AI_MEMORY_GRAPH.md`. Para reglas de trading, lee además `GRAFO_TRADING.md`.
2. Confirma la identidad de Engram cuando corresponda y busca decisiones previas con el proyecto `SMC3.0`; recupera solo el fragmento necesario.
3. Consulta Graphify desde la raíz de `SMC3.0` cuando esté disponible:

   ```powershell
   .venv\Scripts\graphify.exe query "<pregunta del proyecto>" --budget 500
   ```

4. Contrasta las memorias con el código, configuración, pruebas, bitácora y resultados actuales. Engram y los grafos son índices de contexto, no evidencia del estado cambiante.

## Cierre obligatorio

Para cada tarea que haya leído o cambiado el proyecto, incluso si termina bloqueada:

1. Actualiza `docs/ict3/BITACORA_IA.md` con fecha de Ecuador, objetivo, estado, cambios, evidencia/comprobaciones, limitaciones y siguiente paso.
2. Actualiza las relaciones relevantes en `docs/AI_MEMORY_GRAPH.md`. Después, ejecuta `.venv\Scripts\graphify.exe update .` para regenerar el grafo local cuando Windows permita ejecutar esa herramienta.
3. Añade a la conversación de Engram con prefijo `SMC3.0 —` un handoff corto: objetivo, resultado, archivos, evidencia y comprobaciones reales, bloqueadores y próximo paso.
4. No guardes secretos, transcripciones completas, grandes datasets ni cada paso menor. No dupliques la base local en la nube.
5. Si una autorización o herramienta falla, registra `PARTIAL`/`BLOCKED` en los tres registros disponibles y explica exactamente qué falta. No marques la tarea como completada mientras una de las tres escrituras obligatorias siga pendiente.

## Limitación observada

El 2026-12-07, App Control también bloqueó la invocación de `graphify.exe` desde esta sesión. Cuando ocurra, no eludas el control: actualiza el grafo fuente aquí y deja la regeneración/query de `graphify-out/` como pendiente en la bitácora. La generación se completa después de que la política admita una versión firmada o el administrador apruebe el binario.

## Referencias técnicas

- [Eventos de App Control de Windows](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/event-id-explanations) — significado del evento 3077.
- [Referencia de API Engram](https://getengram.app/docs/api-reference) — endpoint MCP y autenticación.
- [Configuración MCP de VS Code](https://code.visualstudio.com/docs/agents/reference/mcp-configuration) — configuración HTTP/OAuth y autenticación propia por cliente.
- [Instrucciones de agentes en VS Code](https://code.visualstudio.com/docs/agent-customization/custom-instructions) — compatibilidad de `AGENTS.md`.
- [Context files de Hermes](https://hermes-agent.nousresearch.com/docs/user-guide/features/context-files) — carga de instrucciones `AGENTS.md` del proyecto.
