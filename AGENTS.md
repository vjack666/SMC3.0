## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.

Rules:
- Run Graphify from this project using `.venv/Scripts/graphify.exe`. Start codebase questions with `query "<question>" --budget 500` when the local graph is available. Use `path`, `explain` and `section` to narrow results before checking the source.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying source or project documentation, run `.venv/Scripts/graphify.exe update .` for a local refresh. Keep graph output local and retain the source allowlist in `.graphifyignore`.

## Contexto y ahorro de tokens

Aplicar esta ruta en trabajos sobre SMC 3.0:

1. Para arquitectura, flujos entre archivos o una pregunta amplia, consultar primero Graphify con un presupuesto de 500 tokens.
2. Para localizar una clase, función, referencia, implementación o diagnóstico Python concreto, usar Serena. Serena está configurada en solo lectura y no debe emplearse para escribir archivos, ejecutar comandos ni guardar memoria.
3. Para una coincidencia textual pequeña o un nombre exacto, usar `rg` antes de leer el archivo; abrir solo los rangos necesarios.
4. Para documentación de bibliotecas, usar Context7 o la documentación oficial y formular una consulta de un solo tema. No enviar credenciales, datos de cuenta ni código privado innecesario.
5. Evitar cargar completos `data/`, `datasets/`, historiales MT5, registros, resultados masivos o archivos de velas. Extraer primero estadísticas o fragmentos dirigidos.
6. Ejecutar primero las pruebas directamente relacionadas y con salida breve. Ampliar la prueba solo cuando el riesgo o un fallo lo justifique.
7. Conservar errores, advertencias, niveles, fechas y cifras que sostienen una conclusión; resumir únicamente el ruido repetitivo.
8. Reutilizar memoria y resúmenes para decisiones históricas, pero comprobar MT5, servidores, cuentas y datos de mercado antes de afirmar un estado actual.

La guía operativa completa está en `docs/AHORRO_TOKENS.md`.

## Contrato obligatorio de memoria para todas las IAs

Antes de trabajar en este proyecto, consulta `docs/CONTRATO_MEMORIA_IA.md`, busca contexto en el Engram Cloud del proyecto y lee el grafo disponible. Al cerrar cada tarea, actualiza la bitácora, el grafo fuente y Engram con evidencia y estado. La memoria local bloqueada no es una segunda fuente; no la uses ni la sincronices. Si Engram o el grafo no están disponibles, registra el bloqueo en lugar de declarar la tarea completa.
