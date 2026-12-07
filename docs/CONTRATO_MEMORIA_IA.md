# Contrato de memoria y grafo para agentes

## Fuente única

- Engram Cloud es la única memoria compartida activa para SMC 3.0. Busca por
  proyecto `SMC3.0`, usa el prefijo `SMC3.0 —` y la etiqueta `smc3.0`.
- Verifica la identidad si la cuenta de Engram es incierta. No guardes claves,
  tokens, credenciales, datos privados de cuenta ni transcripciones completas
  en Engram o en el repositorio.
- La base local histórica no es una segunda fuente de verdad. No copiarla,
  fusionarla ni sincronizarla.

## Inicio de una tarea

1. Lee este contrato, `AGENTS.md` y `docs/AI_MEMORY_GRAPH.md`.
2. Busca decisiones previas relevantes en Engram. Recupera únicamente el
   contexto necesario.
3. Consulta Graphify cuando su binario y el índice local estén disponibles.
4. Contrasta memoria y grafo con el código, las pruebas, los datasets, la
   configuración y los registros actuales. Un recuerdo no certifica una
   condición operacional cambiante.

## Evidencia

- `IMPLEMENTED` significa que el comportamiento existe en el checkout.
- `VERIFIED` exige un comando reproducible, un registro o una observación
  verificable.
- `OPERATIONAL` exige comprobar el estado actual de la instancia, el feed y la
  infraestructura; una prueba histórica no basta.
- Una rama o commit ajenos al checkout consolidado son antecedentes, no
  evidencia automática del árbol actual.

## Cierre obligatorio

1. Actualiza `docs/ict3/BITACORA_IA.md` con fecha y hora de Ecuador, objetivo,
   estado, cambios, evidencia, limitaciones y siguiente paso.
2. Actualiza las relaciones pertinentes de `docs/AI_MEMORY_GRAPH.md`.
3. Ejecuta Graphify si Windows lo permite. Si no, conserva esta limitación
   explícitamente; no declares el índice regenerado.
4. Guarda un handoff breve en Engram con resultado, archivos, comprobaciones,
   bloqueadores y siguiente paso.
5. Si una de las escrituras falla, registra `PARTIAL` o `BLOCKED` en las que
   sigan disponibles y no marques la tarea como completa.
