# Fase 5 — Contrato del servidor local

## Orden de trabajo para los agentes

**Mandato.** Cierra el contrato del bloque existente antes de usarlo como base de interfaz.

1. **Agente de contrato.** Documenta la autoridad activa D1/H4/H1/M15, el expediente causal y el bloque de compatibilidad `load`. Para cada campo registra tipo, unidad, nulabilidad, procedencia y significado. Indica qué se conserva en `ict3_breaks`.
2. **Agente de HTTP.** Valida respuestas de lectura en servidor local y casos de corte o parámetros inválidos conforme al contrato existente. Comprueba cabeceras, validaciones vigentes y ausencia de rutas de órdenes mediante pruebas de contrato ordinarias. Separa resultados simulados de verificaciones con MT5.
3. **Entregable de Hermes.** Diccionario, ejemplos JSON y pruebas de compatibilidad. Aceptación: los consumidores existentes siguen leyendo el formato previo; el contrato activo distingue sin retest de retest M15 observado, y conserva las categorías antiguas para lectura histórica.

## Objetivo
Exponer el expediente ICT 3.0 con versionado y compatibilidad.

## Trabajo
- Mantener `/api/ict` y añadir `ict3` versionado.
- Documentar estados, POI, marcos activos y pendientes. El bloque de carga M5/M1 se conserva como compatibilidad histórica y no activa solicitudes.
- Conservar validaciones de símbolo, marco, corte, `127.0.0.1`, Host, Origin, `no-store` y `nosniff`.
- No crear rutas de órdenes, cuenta o posiciones.
- Probar respuestas válidas, cortes inválidos, host prohibido y rutas de trading inexistentes.

## Delegación y aceptación
Delegar esquema/compatibilidad, HTTP y superficie de ataque. Clientes antiguos deben seguir funcionando, el flujo activo debe declarar M15 como autoridad y el servidor debe permanecer de solo lectura.
