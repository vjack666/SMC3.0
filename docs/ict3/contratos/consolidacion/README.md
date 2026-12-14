# Contratos de aceptación — consolidación ICT 3.0
**Plan de ejecución propuesto · 14-12-2026 · America/Guayaquil**
**Estado inicial: PARTIAL / NO-GO operativo.** Estos documentos concretan los criterios de aceptación del [plan maestro](../../00_PLAN_TRABAJO_ICT3.md), única cola de tareas; no lo sustituyen, no cambian estrategia ni autorizan despliegue, órdenes o modificaciones de producción.

## Objetivo en palabras simples
Rescatar todo lo que ya hicieron los agentes, reunirlo en una sola versión, demostrar que funciona sin usar datos del futuro, certificar qué histórico sirve y, finalmente, comprobar el funcionamiento de Eva y sus capturas. Mantener un solo responsable por escritura y no repetir trabajos existentes.

## Orden y puertas
| Orden | Contrato | Resultado exigido |
|---|---|---|
| 1 · P0 | [C01 — Preservación](C01_PRESERVATION.md) | Inventario y respaldo verificable de todo trabajo recuperable; exclusiones justificadas. |
| 2 · P0 | [C02 — Integración](C02_INTEGRATION.md) | Un candidato aislado, fuentes reconciliadas y pin ICT2 exacto. |
| 3 · P0 | [C03 — Proveedores y sesiones](C03_PROVIDER_DATA_SESSIONS.md) | D1 real y cerrada, rutas 31 MT5/2 Dukas, captura y publicación fail-closed. |
| 4 · P1 | [C04 — Causalidad y gráficos](C04_CAUSALITY_CHARTS.md) | Motor, radar, API, exportación y cuatro gráficos con una misma fuente y corte. |
| 5 · P0 para replay | [C05 — Histórico B4](C05_HISTORICAL_CERTIFICATION_B4.md) | Recibos, calendarios y clasificación de intervalos; no falsificar cobertura. |
| 6 · P0 | [C06 — Validación offline](C06_OFFLINE_RELEASE_VALIDATION.md) | Suite integrada reproducible y revisión independiente en SHA exacto. |
| 7 · P0 | [C07 — Operación controlada](C07_OPERATIONAL_CERTIFICATION.md) | Prueba de Eva, publicación/lectura, 10/10 sesiones; requiere autorización separada. |

C03/C04/C05 pueden avanzar en paralelo tras preservar la fuente y coordinar el contrato común; C06 integra el resultado. La aceptación histórica de C05 es puerta para replay real, no condición para fingir una certificación operativa. C07 nunca se ejecuta solo por publicar documentación. El cierre completo exige las puertas aplicables y evidencia independiente.

## Base verificable (no equivale a runtime)
- Main: [6dd8c7f](https://github.com/vjack666/SMC3.0/commit/6dd8c7f578047171454886a149c88bf89b539202).
- Candidato unificado: [894a2b2](https://github.com/vjack666/SMC3.0/commit/894a2b2d77d4d88f4b016f38a0491fa6b49dd227), 6 commits por delante de main a la consulta. [Consolidación](https://github.com/vjack666/SMC3.0/blob/integration/ict3-unified/docs/ict3/CONSOLIDACION_INTEGRAL_20261211.md).
- 462 PASS/7 SKIP reportados en candidato anterior; M3–M6 379 PASS reportados el 14-dic en Engram, en revisión local distinta. No sumar ni extrapolar. B4 0/1.032 reportado. PC/worktrees/Eva no inspeccionados desde esta revisión.
- Londres 14-dic: reconstrucción histórica reportada, no original ni canónica. No analizar NY sin permiso. El plan maestro y el [contrato de payload](../../CONTRATO_ICT3_DICCIONARIO.md) siguen vigentes.

## Reglas comunes y entrega
D1/H4/H1/M15; 31 MT5 y solo Brent/WTI Dukascopy; PARTIAL donde falte evidencia; OBSERVE_ONLY_NO_ORDER y entry_authorized=false; cero órdenes. No M5/M1 activos, datos inventados, fallbacks, GitHub Actions, producción, merge o despliegue sin permiso. Proteger secretos y derechos de datos. Mantener cambios técnicos en entorno aislado.
Cada responsable debe informar ID ICT/Cxx, estado (PROPOSED / IMPLEMENTED / VERIFIED / OPERATIONAL / BLOCKED / PARTIAL), SHA, evidencia, comando y resultado, límites, próximo paso y responsable. Actualizar bitácora, grafo fuente y Engram; Graphify local si disponible. Dot informa únicamente deltas relevantes. Si se exige GPT-6 Luna medio, comprobar metadatos antes de delegar; sin sustitución.
**Primer paso:** C01; congelar y respaldar cada worktree sucio, confirmar inventario local vs remoto, y entregar matriz de disposición antes de importar cambios. El plan no acredita que estos trabajos se hayan realizado.
