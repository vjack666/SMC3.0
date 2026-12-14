# Plan maestro de trabajo ICT 3.0

**Única autoridad de tareas · 10-12-2026.** Directorio canónico: `docs/ict3/`. Este plan sustituye las colas anteriores; la evidencia histórica se conserva. Estado general: motor observacional implementado; certificación operativa y cobertura recurrente siguen pendientes.

## Índice canónico

| Documento | Función |
| --- | --- |
| Este plan | Prioridades, responsables, dependencias, aceptación y pruebas |
| [MASTER_SPEC.md](MASTER_SPEC.md) | Autoridad técnica y alcance |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Componentes y flujo |
| [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) | Estado por revisión y evidencia |
| [DATA_AUDIT.md](DATA_AUDIT.md) | Procedencia e integridad de datos |
| [DEPENDENCY_MAP.md](DEPENDENCY_MAP.md) | Dependencias y bloqueos |
| [DETECTOR_AUDIT.md](DETECTOR_AUDIT.md) | Detectores, causalidad y límites |
| [Contrato del payload](CONTRATO_ICT3_DICCIONARIO.md) | Contrato versionado |
| [Tesis](THESIS_ICT3.md), [causalidad](CUTOFF_ASOF_REGLA_CAUSAL.md) | Reglas de observación |
| [Operación Londres](OPERACION_LONDRES.md) | Procedimiento y evidencia histórica |
| [Protocolo OOS](FASE_07_PROTOCOLO_OOS.md) | Evaluación observacional, no rentabilidad |
| [BITACORA_IA.md](BITACORA_IA.md) | Registro de hitos y bloqueos |

Los seis documentos antes situados en `docs/specs/ict3_master/` se centralizan aquí; sus rutas antiguas solo redirigen. Los archivos históricos de fase y lotes no constituyen nuevas colas de trabajo. Los snapshots, auditorías y datasets son evidencia y no se mueven.

## Invariantes y responsables

- Proveedores de sesiones: MT5 para 31 instrumentos y Dukascopy exclusivamente para UKOUSD/USOUSD (Brent/WTI), con procedencia, reloj, frescura y velas cerradas propios por proveedor. No sustituir MT5 por Dukascopy para los otros instrumentos. D1/H4/H1/M15; M15 mínimo. M5/M1 retirados de la autoridad activa; no usarlos en confirmación, seguimiento o replay vigente.
- `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`; cero órdenes, también en DEMO en este flujo observacional. Un POI o retest no autoriza entrada.
- Corte causal PIT/as_of, identidad del POI original, cero velas futuras o niveles inventados. No reemplazar precios MT5 con fuente externa fuera de la excepción explícita UKOUSD/USOUSD.
- Universo solicitado en snapshots actuales: 33 instrumentos; 26 pares son el estudio histórico, no el denominador actual. Discovery dinámico; watchlist es salida; cambio de universo requiere aprobación.
- Separar IMPLEMENTED, VERIFIED, OPERATIONAL, FULL/PARTIAL y CANONICAL/RECOVERY. Solo cerrar un alcance concreto con commit, prueba y evidencia.
- ChatGPT coordina auditorías Londres/NY, macro e informes. Codex/agentes locales ejecutan tareas técnicas autorizadas. Hermes inactivo hasta autorización. Rubén aprueba alcance, universo y riesgos. Un propietario de escritura por tarea, revisión independiente y sin duplicados.

## Resultados constatados, no extrapolar

- **VERIFIED por revisión:** [PR #2](https://github.com/vjack666/SMC3.0/pull/2) fusionado el 07-12 a las 22:49:53Z; HEAD final `9d34da4e4a629da7ae53d2ea76bde83fa18ed9d0`, [CI run 47937511753](https://github.com/vjack666/SMC3.0/actions/runs/47937511753) completed/success. No acredita el servicio local.
- **VERIFIED documental histórico:** bitácora 07-12 17:30 registra 222 pytest PASS, 186 unittest OK, compileall, sintaxis JS y diff check PASS con ICT2 fijado. No reejecutadas aquí. 236 pruebas del corte anterior no equivalen a suite integral.
- **VERIFIED técnico / PARTIAL cobertura:** [manifiesto Londres 09-12](../../reports/ict3_london/snapshots/2026-12-09/london_0815/manifest.json), [validación Londres 09-12](../../reports/ict3_london/snapshots/2026-12-09/london_0815/validation.json): 190 archivos declarados verificados, 31/33 = 93,94%, 9 checks PASS, corte 03:15 Ecuador, MT5, modo observación, esquema 0.2-research. No se recalcularon todos los hashes.
- **PARTIAL:** [recuperación parcial 08-12](https://github.com/vjack666/SMC3.0/commit/25ec6a3d242f1c85faa2581b746c2b62f2edd004), Londres/NY 31/33; Londres PASS estructural, NY PARTIAL/no publicable. UKOUSD y USOUSD faltan también el 09-12.
- **PENDING al corte consultado:** [latest NY](../../reports/ict3_newyork/latest.json) apunta al 01-12; no hay NY 09-12 en el árbol base. No tratar el puntero como información del día.
- **SUPERSEDED:** órdenes de trabajo de Hermes y confirmación M5/M1 histórica, no se reactivan ni cuentan como pendientes.
- Consultar [estado detallado](IMPLEMENTATION_STATUS.md). Ninguna de estas comprobaciones cierra por sí sola la certificación operativa.

## Backlog único

P0 bloquea certificación; P1 entrega análisis; P2 investigación y control. Cada entrega incluye revisión, comando, resultado, evidencia, límites y siguiente paso. Los criterios de recurrencia y simulación son propuestas sujetas a aprobación.

| ID, prioridad, estado | Responsable | Dependencias | Aceptación y pruebas |
| --- | --- | --- | --- |
| ICT-01 · P0 · PENDING — activación | Codex/local; ChatGPT verifica | Contrato y acceso PC | HEAD, PID/ruta/intérprete, health/API/UI 8766, feed DEMO, modo y rollback verificados; probar arranque, reinicio, reconexión, no duplicación y apertura de app sin reiniciar servidor. Suite con ICT2 fijado de revisión exacta, cero órdenes. |
| ICT-02 · P0 · PARTIAL — cobertura | Agente MT5/proveedor; ChatGPT verifica | Catálogo y rutas aprobadas | PR #3 incorpora Dukascopy para UKOUSD/USOUSD; diagnósticos DEMO Londres/NY dieron 33/33 y 132/132. Falta una captura LIVE dentro de ventana y procedencia fresca por sesión. No atribuir el diagnóstico local a producción. |
| ICT-03 · P0 · PARTIAL — snapshots | Publicador local; ChatGPT audita | ICT-01/02 para FULL | PR #3 fusionado: corte +15, IANA/DST, frescura, hashes, proveedor y corte causal; CI y pruebas pasan. Falta promoción canónica nueva y lectura remota positiva de Londres y NY. Probar fecha, offset, falta M15, hash, dato viejo, DST. |
| ICT-04 · P0 · PARTIAL — publicación | Agente publicación; ChatGPT revisa | ICT-02/03 | Implementada promoción atómica/idempotente y lectura que rechaza latest viejo. Diagnósticos del 10-12 siguen `no_publish`; falta publicación remota y lectura certificada de ambos mercados. Probar 33/33, 31/33, fallo, timeout, recuperación y esquemas. |
| ICT-05 · P0 · IN_PROGRESS — recurrencia | Supervisor local; ChatGPT auditor | ICT-01–04 | Criterio: cinco días hábiles, 10/10 sesiones completas del universo aprobado, logs/horas/hash, sin intervención ni duplicación. Captura/lectura Londres 08:15 y NY 08:15 habilitadas para iniciar canarios el 11-12; Londres 08:30 y publicadores legacy permanecen deshabilitados. Aún faltan 10/10 y probar caídas MT5/red/GitHub. |
| ICT-06 · P1 · PARTIAL — OHLC | Agente datos MT5 | ICT-01/03/04 | Software de captura/export causal implementado y 34 pruebas focales pass en candidato aislado. Pendiente captura autorizada real que certifique las cuatro series cerradas por símbolo/corte, precisión, UTC, procedencia, huecos/calendario, conteos/hashes, muestra terminal y equivalencia motor→sidecars→manifest. Separar barras del bundle compacto. |
| ICT-07 · P1 · PARTIAL — gráficos | Agente visualización; ChatGPT | ICT-06, POI/eventos/liquidez del mismo corte | Renderer offline implementado y 4 gráficos deterministas por fixture; aceptación operacional pendiente de 4/4 gráficos por instrumento con OHLC real certificado, leyenda y cotejo de POI/eventos/liquidez/coordenadas contra JSON/OHLC/fuente/corte. Chart objects no sustituyen velas. No declarar completo hasta captura autorizada y gates live. |
| ICT-08 · P1 · PARTIAL — macro | ChatGPT | ICT-03, fuentes oficiales | Tesis fechada por divisa: catalizadores, anterior/consenso/publicado si verificables, hora Ecuador, transmisión, riesgo, confirmación/invalidez. Probar conflicto/revisión y desfase. No sustituir precios MT5. |
| ICT-09 · P1 · PARTIAL — selección e informes | ChatGPT + local | ICT-03/06–08 | Selección dinámica, cero candidatos válido; EUR/USD piloto no hard-code. Informe DD-MM-AAAA sesión, cuatro gráficos, POI/liquidez, condiciones cumplidas/pendientes, macro, escenarios e invalidación. Probar cero candidatos, cambio prioridad, doble sesión, parcial, idempotencia. No inventar stop/TP/R:R. |
| ICT-10 · P2 · PENDING — filtros y rigidez | ChatGPT + cuantitativo | ICT-03/06, contrato | Razones WAIT y transiciones por símbolo, sesión, esquema, revisión y denominador; distinguir bloqueos duros vs filtros candidatos. Muestra histórica de 15 evaluaciones no representativa. Replay causal, conservador/adaptativo, un cambio a la vez. |
| ICT-11 · P2 · PENDING — simulación independiente | Cuantitativo; ChatGPT revisa | ICT-06/10; reglas aprobadas | Restringir OOS activo a D1/H4/H1/M15, prueba negativa M5/M1; separar observación de simulación de riesgo: reglas causales, stop/TP hipotéticos, costes, ambigüedad intrabar conservadora, OOS/walk-forward, expectativa y drawdown. Cero órdenes. |
| ICT-12 · P2 · PENDING — control documental | ChatGPT; local aporta logs | Transversal | Registro por tarea: fecha Ecuador, revisión, evidencia, límites, siguiente paso; no duplicar planes. Grafo fuente, Graphify local, handoff Engram y resumen semanal verificables. |

## Puertas y siguiente paso

1. G1 (01/02): revisión activa y universo.
2. G2 (03/04): snapshots y política de promoción verificables.
3. G3 (06–09): piloto EUR/USD con cuatro series/gráficos y macro.
4. G4 (05/12): recurrencia propuesta 10/10 sesiones y registro.
5. G5 (10/11): replay y simulación reproducibles, sin autorización de ejecución.

Prioridad inmediata M2: canarios LIVE de Londres y NY dentro de ventana, publicación y lectura remota positiva, recuperación bajo fallos y recurrencia 10/10. En paralelo, conservar los otros gates P0/P1 sin declarar su certificación. No ejecutar órdenes desde este documento.

## Archivo histórico

El [plan anterior](https://github.com/vjack666/SMC3.0/blob/28d16fdadca5ad363ef2070cb3b24c319982c49c/docs/ict3/00_PLAN_TRABAJO_ICT3.md), el [plan Hermes histórico](https://github.com/vjack666/SMC3.0/blob/28d16fdadca5ad363ef2070cb3b24c319982c49c/docs/ict3/PLAN_HERMES_REVISION_IA.md) y el [estudio histórico de 26 pares](../research/ICT3_SIMULACION_26_PARES.md) son antecedentes. Las fases 1–3, 5–7 se registraron aceptadas en alcance histórico; la fase 4 M5/M1 fue aceptada históricamente y está supersedida. Fase 8 seguía parcial. No elevar esos estados a operación actual. Los registros originales permanecen accesibles mediante historial Git.
