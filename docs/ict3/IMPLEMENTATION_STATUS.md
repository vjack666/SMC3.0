# Estado de implementación ICT 3.0

Corte documental 09-12-2026, revisión base `28d16fdadca5ad363ef2070cb3b24c319982c49c`. [Plan maestro](00_PLAN_TRABAJO_ICT3.md) gobierna tareas. IMPLEMENTED = código presente; VERIFIED = evidencia para revisión y alcance concretos; OPERATIONAL = proceso/feed/ejecución frescos; PARTIAL = incompleto; PENDING/BLOCKED = aceptación pendiente/dependencia; HISTORICAL/SUPERSEDED = no ejecutar.

| Área | Estado | Evidencia y límite |
| --- | --- | --- |
| Perfil D1/H4/H1/M15, POI causal, estados, observe-only | IMPLEMENTED | [MASTER_SPEC](MASTER_SPEC.md), contrato y CI por revisión; no implica servicio activo |
| PR #2 y CI | VERIFIED | [PR #2](https://github.com/vjack666/SMC3.0/pull/2) fusionado 07-12 22:49:53Z; HEAD 9d34da4e4a629da7ae53d2ea76bde83fa18ed9d0, [CI run 47937511753](https://github.com/vjack666/SMC3.0/actions/runs/47937511753) success |
| Suite local 07-12 17:30 | VERIFIED documental histórico | Bitácora: 222 pytest, 186 unittest, compileall, JS y diff check PASS con ICT2 fijado. 236 pruebas de corte anterior eran parciales; no reejecución aquí |
| OOS sintético | VERIFIED histórico | 18 pruebas 07-12; no cobertura real/rentabilidad |
| Rechazo OOS M5/M1 | PENDING | En revisión base ict3_oos.py conserva SECONDS M5/M1 e inventario default D1/M15/M5/M1; trabajo de otra rama no certifica main |
| Confirmación M5/M1 activa | SUPERSEDED | Retirada del productor; no tarea pendiente |
| Entrada/stop/objetivo/expiración operables | FUERA DE ALCANCE | No contrato activo; simulación separada requiere reglas aprobadas |
| Londres/NY 08-12 | PARTIAL | 31/33; [recuperación parcial 08-12](https://github.com/vjack666/SMC3.0/commit/25ec6a3d242f1c85faa2581b746c2b62f2edd004) |
| Londres 09-12 | VERIFIED técnico / PARTIAL cobertura | [manifiesto Londres 09-12](../../reports/ict3_london/snapshots/2026-12-09/london_0815/manifest.json), [validación Londres 09-12](../../reports/ict3_london/snapshots/2026-12-09/london_0815/validation.json); 31/33, 190 archivos declarados verificados, 9 PASS, 03:15 Ecuador, observe-only. No rehash integral |
| NY 09-12 | PENDING al corte | [latest NY](../../reports/ict3_newyork/latest.json) apunta al 01-12; árbol base sin NY 09-12 |
| M2 proveedores UKOUSD/USOUSD | IMPLEMENTED / LIVE PENDING | PR #3 fusionado: rutas Dukascopy Brent/WTI; diagnósticos DEMO 10-12 completos en ambos cortes, no canónicos ni publicados |
| PR #3 sesiones Londres/NY | VERIFIED por revisión | Fusionado en `105f2c985a57316bc3622e8ccf3480c65f1c6980`; Actions run 13 success en HEAD `a2745bf`; cobertura operativa aún pendiente |
| Captura diagnóstica 10-12 | VERIFIED local / NO-PUBLISH | Londres y NY: 33/33 símbolos, 132/132 series, reloj y estructura PASS; `live_capture=false`, `advance_gpt=false` |
| Publicación remota M2 | PARTIAL | Latest remoto antiguo fue rechazado para 10-12; falta promoción y lectura positiva de snapshots nuevos |
| Recurrencia M2 | IN_PROGRESS | Cuatro tareas de captura/lectura Londres 08:15 y NY 08:15 habilitadas con siguiente ventana el 11-12; aún no hay canario ni 10/10 |
| OHLC real y cobertura histórica | INSUFFICIENT_EVIDENCE | [DATA_AUDIT](DATA_AUDIT.md), bundle no sustituye barras |
| Gráficos, selección, macro recurrente | PENDING/PARTIAL | No evidencia de entrega automatizada integral |
| 8766 y recurrencia | PENDING | Sin acceso al PC/terminal; no evidencia de 10/10 sesiones FULL |
| Hermes | SUPERSEDED como ejecutor activo | Desactivado; ChatGPT coordina y local ejecuta |

No sumar pruebas de revisiones distintas. Diferenciar revisión del motor f453bf2 y HEAD de SMC 3.0. Un PASS no prueba FULL ni OPERATIONAL. Ausencia ICT2 en worktree histórico no es bloqueo permanente. Cambiar estados solo por evidencia.
