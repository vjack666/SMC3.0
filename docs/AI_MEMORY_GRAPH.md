# Grafo fuente de memoria y trazabilidad IA

Este archivo es la relación documental compacta que deben conservar los
agentes. El índice generado de Graphify es local y reproducible; un resultado
antiguo no demuestra que el grafo siga actualizado.

```mermaid
flowchart LR
  Agents["Codex · VS Code · otros agentes"]
  Rules["AGENTS.md + CONTRATO_MEMORIA_IA.md"]
  Engram["Engram Cloud"]
  Source["AI_MEMORY_GRAPH.md"]
  Graphify["graphify-out/graph.json"]
  Log["docs/ict3/BITACORA_IA.md"]
  Evidence["Código · tests · datasets · registros"]
  Validation["VALIDATION-20261207"]
  PullRequest["PR #2\n108ce21"]
  ICT2["motor_smc/fuentes/ict2 @ f453bf2"]
  Canonical["docs/ict3/"]
  Plan["00_PLAN_TRABAJO_ICT3.md"]
  M15["Perfil D1/H4/H1/M15"]
  Weekly["Informes semanales documentales"]
  Sessions["Certificación Londres / Nueva York"]
  Recovery["25ec6a3 · recuperación 31/33"]
  DemoCatalog["MetaQuotes-Demo · catálogo verificado"]
  B4["B4 · archivo aceptado 0/1.032"]
  DemoPackage["Paquete Demo separado · fixture de frontera"]

  Agents -->|lee| Rules
  Agents -->|busca y guarda handoff| Engram
  Agents -->|verifica afirmaciones contra| Evidence
  Agents -->|actualiza| Source
  Agents -->|registra cierre| Log
  Validation -->|registra evidencia| Log
  Validation -->|contrasta| Evidence
  Validation -->|ejecuta suites con| ICT2
  PullRequest -->|integrable sin conflictos hacia| Validation
  PullRequest -->|CI success en HEAD final| Evidence
  Source -->|update cuando esté permitido| Graphify
  Canonical -->|contiene única cola| Plan
  Plan -->|aceptación verificable| Evidence
  Canonical -->|describe| M15
  Canonical -->|cita| Evidence
  Weekly -->|resume sin alterar fuentes| Log
  Weekly -.->|estado de automatización debe verificarse| Evidence
  Sessions -->|exige cobertura 33/33 y frescura| DemoCatalog
  Sessions -->|regresión de publicación parcial| Recovery
  Recovery -->|SHA-256 cotejado con GitHub| Evidence
  Sessions -->|avance y bloqueos operativos| Log
  B4 -->|conserva conteo y exige procedencia/calendario| Evidence
  DemoPackage -.->|solo evidencia de frontera; no acredita B4| B4
```

## Nodos vigentes

| Nodo | Autoridad | Relaciones |
| --- | --- | --- |
| `ENGRAM-CLOUD` | Memoria compartida activa por OAuth. | Contexto entre sesiones y handoffs; no sustituye evidencia local. |
| `AI-GRAPH-SOURCE` | `docs/AI_MEMORY_GRAPH.md`. | Fuente de relaciones para Graphify y actualización por tarea. |
| `AI-LOG` | `docs/ict3/BITACORA_IA.md`. | Registra cierres, evidencia, bloqueos y siguientes pasos. |
| `ICT3-CANONICAL-DOCS` | `docs/ict3/`. | Centraliza arquitectura, estado, datos, dependencias, detectores y especificación. |
| `M15-ONLY-PROFILE` | `ict.py`, `ict3_contract.py` y tests del flujo activo. | D1/H4/H1/M15; M15 observa ruptura, POI y retest. M5/M1 no se solicitan en el flujo M15 activo. |
| `OBSERVE-ONLY` | `ict3_contract.py` y payload ICT3. | `mode=OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`. No constituye autorización de trading. |
| `WEEKLY-DOC-REPORT` | Bitácora y reportes semanales. | Puede resumir implementación, verificación y operación por separado. Su calendario o ID debe comprobarse antes de llamarlo activo. |
| `SESSION-CERTIFICATION` | Herramientas y pruebas de `tools/london/`. | Frescura, cobertura de 33 instrumentos y validación remota condicionan el puntero que consume GPT. La bitácora registra la evidencia operativa por separado. |
| `DEC08-PARTIAL-RECOVERY` | Manifiestos en el commit `25ec6a3`. | 31 de 33 instrumentos en ambas sesiones. Los hashes corroboran integridad de la evidencia parcial. |
| `ICT2-PINNED` | `motor_smc/fuentes/ict2`, HEAD `f453bf2a9d35997cec774048a7ead25237399ac9`. | Runtime externo presente y fijado en el árbol validado. |
| `VALIDATION-20261207` | `docs/ict3/BITACORA_IA.md`, validación integral del diff no comprometido. | `pytest -q`: 222/222; `unittest discover -v`: 186/186; compileall, `node --check app.js` y `git diff --check`: PASS. Sin fallos ni skips; una advertencia no fatal de Pandas4 en ICT2. |
| `PR-ICT3-CONSOLIDATION-2` | Pull request `vjack666/SMC3.0#2`. | Fusionado el 07-12 22:49:53Z; HEAD final 9d34da4e4a629da7ae53d2ea76bde83fa18ed9d0, CI run 47937511753 success. El primer HEAD `108ce21` no tenía workflow en `main`/HEAD y recibió cero checks. El corte siguiente añade `.github/workflows/ict3-validation.yml` para PR/push a `main` con ICT2 fijado y suites completas. |

## Relaciones de arquitectura

- `diario.py` aporta lecturas MT5 cerradas.
- `ict.py` fija el perfil D1/H4/H1/M15, el corte causal y el payload.
- `ict3_link.py` conserva la identidad causal del POI y la máquina de estados.
- `ict3_contract.py` publica y valida los invariantes observe-only.
- `ict3_confirm.py` conserva compatibilidad histórica M5/M1, pero el productor
  M15 activo no la usa para confirmar.
- `ict3_oos.py` mantiene cobertura sintética y real pendiente; su implementación
  todavía conoce segundos M5/M1, por lo que no se debe afirmar que rechaza esos
  marcos sin una comprobación adicional.

## Frescura

Graphify `update .` se ejecutó el 2026-12-07 con código de salida 0 usando el
binario del checkout vecino `SMC3.0\.venv\Scripts\graphify.exe`. La allowlist
admite únicamente `AGENTS.md`, el grafo fuente, el contrato de memoria y la
bitácora entre los documentos del proyecto; no incluye `data/`, `datasets/`,
`logs/`, runtime ni auditorías históricas. El índice resultante debe
regenerarse y verificarse después de cada cambio de esos cuatro documentos.
Los conteos de otras ramas o chats no se tratan como estado actual.

## Consolidación 09-12-2026

`docs/ict3/00_PLAN_TRABAJO_ICT3.md` es la única cola activa. Las seis especificaciones se centralizan en `docs/ict3/`; rutas previas redirigen. Hermes y los encargos M5/M1 son históricos; ChatGPT coordina y los agentes locales implementan. El grafo generado local no se ha regenerado en esta revisión remota.

### Módulo 2 — integración local del PR #3 y Dukascopy (2026-12-10)

- `tools/london/run_daily.py` es el pipeline compartido por las tres ventanas de sesión; `tools/ny/run_daily.py` delega `newyork_0815` al mismo `run_session`.
- `provider_routing.py` mantiene MT5 para 31 símbolos y Dukascopy para UKOUSD/USOUSD. Las pruebas ejercitan corte IANA, selección de proveedor, feed/hash, certificación, idempotencia, gate remoto y fachada NY.
- Candidato local en checkout PR: merge de `ed9f4a3` y `cb07ef3`; suites `tools/london/tests` + `tools/ny/test_export_newyork.py` y `compileall` terminaron con código 0. Estos son resultados offline, no certificación live.
- Faltan captura MT5 integral en checkout operativo, promoción/lectura remota de ambos mercados y 10/10 ciclos. Las tareas siguen deshabilitadas y no se publicó el candidato.

- Diagnósticos read-only end-to-end en MetaQuotes-Demo el 2026-12-10: NY 08:15 y Londres 08:15 alcanzaron 33/33 instrumentos y 132/132 marcos, con estructura y reloj PASS; `live_capture=false`/GPT bloqueado por ser ejecuciones `LOCAL_DIAGNOSTIC` fuera de ventana. No se modificaron punteros ni se publicaron.
- Hallazgos corregidos localmente: extracción incorrecta de `symbol_resolution.json`, rechazo de los tres aliases exactos account-scoped y requisito de progreso del último tick demasiado estricto para muestras con misma resolución temporal. Tests verifican la clave del artefacto, la allowlist de aliases y muestreo de reloj distinto.

### Módulo 2 — CI y gate contra latest obsoleto (2026-12-10)

- El candidato PR #3 en `417666b` pasa CI run 11 (Node, compileall, pytest, unittest). Está abierto y mergeable.
- `certify_latest` leyó remotamente ambos punteros al solicitar 2026-12-10: Londres/NY respondieron `CANONICAL_BLOCKED` y `advance_gpt=false`; esto verifica el rechazo de latest de fecha anterior, pero no prueba lectura positiva de una publicación nueva.
- Diagnósticos locales de ambos cortes verificaron 33/33 y 132/132 con estructura, reloj y observe-only en PASS. Son `LOCAL_DIAGNOSTIC`, sin promoción; `live_capture=false` por ejecución fuera de ventana y `no_publish`.
- Módulo 2 sigue PARTIAL: canarios LIVE, promoción/lectura positiva, recuperación de proveedor real y 10/10 faltan.
### Módulo 2 — actualización CI/estado operativo (2026-12-10)

- `PR-ICT3-M2-3` apunta a `fcb7d0a9f74cc9d99cfdd61c3c3fe68093c48ea7`, abierto y mergeable; Actions run 12 success.
- Read-only diagnostics London/NY: 33/33 instrumentos y 132/132 series en ambas; `LOCAL_DIAGNOSTIC`, `no_publish`, fuera de ventana, sin avance del puntero.
- El lector remoto solicita fecha 2026-12-10 y rechaza los latest anteriores para ambos mercados (`CANONICAL_BLOCKED`, `advance_gpt=false`).
- Las tareas capture/read continúan deshabilitadas. M2 permanece `PARTIAL / NO-GO`; bloquean canarios LIVE, promoción/lectura positiva, recuperación live y recurrencia 10/10.
### Módulo 2 — aislamiento del runtime de publicación (2026-12-10)

- PR #3 se fusionó en main como `105f2c985a57316bc3622e8ccf3480c65f1c6980`; run 13 pasó en el HEAD `a2745bf`.
- El publicador exige checkout Git de salida sincronizado con main. La raíz operativa local tiene una rama distinta y cambios de usuario; no debe usarse para publicación.
- La siguiente integración separa checkout de salida, engine_root, archivo externo de configuración de cuenta y archivo histórico Dukascopy. El dispatcher acepta los dos paths externos sin escribir secretos al repositorio.
- Suite candidata: 108 tests pass, compileall y diff check pass. Las tareas siguen deshabilitadas; primero requiere PR/CI, checkout runtime limpio y canario LIVE.
### Módulo 2 — inicio de los canarios LIVE (2026-12-10)

- PR #4 merge commit `e4cca4793febc282f4c9d110de7f82bbcdef2459`; Actions run 17 success.
- Runtime checkout limpio coincide con main; engine/profile 33 símbolos y rutas externas de cuenta `MetaQuotes-Demo` + archivo histórico Dukascopy fueron preflight read-only.
- Cuatro tareas de captura/lectura Londres 08:15 y Nueva York 08:15 habilitadas para iniciar el 11-12. Londres 08:30 y publishers legacy siguen deshabilitados; la consulta no encontró publicadores de sesión duplicados.
- La recurrencia 10/10 está en curso, sin canario live contabilizado aún. El primer push real a main y lectura canónica deben confirmarse en las ventanas.

### Módulo 2 — revalidación previa de recurrencia (2026-12-10)

- `M2-TASKS-20261210` → cuatro tareas Windows Londres/NY 08:15: `Enabled=true`, dispatcher en runtime `03f2cce`, `HAS_NOT_RUN`; los latest remotos siguen en 2026-12-09 Londres y 2026-12-01 NY.
- `M2-TASKS-20261210` → `docs/ict3/OPERACION_LONDRES.md`: corrige el estado obsoleto que describía las seis tareas de sesión como deshabilitadas; mantiene `PARTIAL / NO-GO` hasta capturas LIVE, publicación/lectura positivas, recuperación y 10/10.
- `M2-TASKS-20261210` → `docs/ict3/BITACORA_IA.md`: evidencia read-only, horarios de invierno y siguiente verificación previa al corte del 11-12.
- `M2-TASKS-20261210` → `tools/london/tests`: 13 offline tests pass for provider failure, stale feed, no-pointer replacement, failed push with retry, idempotency, non-promotion of recovery, and exact-bundle retry; not live outage evidence.
- `M2-TASKS-20261210` → `docs/ict3/BITACORA_IA.md`: records runtime re-alignment to main commit `03f2cce` and preflight counts (33 symbols, 31 MT5/2 Dukascopy, 3284 archive CSV); no MT5 initialization, publication, or live run.
- `M2-FEED-PREFLIGHT-20261210` → MT5 DEMO: read-only connection succeeded; 31/31 assigned symbols resolved and had a tick without `symbol_select`; no OHLC capture, freshness certificate, or publication.
- `M2-FEED-PREFLIGHT-20261210` → `docs/ict3/BITACORA_IA.md`: records live feed readiness at 11:40 Ecuador while retaining session-window freshness and closure checks as pending.

### Módulos 3–6 / ICT-06 y ICT-07 — candidato aislado (2026-12-11)

- `ICT3-M3-M6-20261211` → `docs/ict3/REPORTE_CIERRE_CANDIDATO_M3_M6_ICT06_07_20261211.md`: M3 captura/export causal y charts con estado `NO CERTIFICADO` ante gaps/calendario pendiente; M5 fixture sintético y causal; M6 broker transition, API/time provenance UTC y E2E Node local.
- `ICT3-M3-M6-20261211` → regresión completa aislada `pytest -q`: 345 pass, un warning de Pandas4 en pin ICT2, sin módulos excluidos. Pin `f453bf2` enlazado temporalmente en el candidato para probar y retirado al finalizar; `test_ict3_link.py` conserva ambos paths `tools`.
- `ICT3-M3-M6-20261211` → M4 mantiene 0/1.032 B4 aceptados; faltan recibo autoritativo de adquisición y calendario versionado. Resultados offline no dan crédito live/M2; runtime/producción sin cambios y sin órdenes.
- `ICT3-M3-M6-20261211` → siguiente aceptación: capturas reales autorizadas con motor/sidecars/manifest/charts concordantes; confirmar health 8766, rollback y runtime en ventana segura antes de despliegue autorizado.
- `M2-ICT3-DUKA-PROMOTION-20261211` → M2 informó promoción de `dukascopy_session.py` a las 17:46 UTC (SHA `d9f91facc58797d5db688695f0ccd2d8b7382c03b5f7c6dfc37acdd1f2cf853f`, rollback `d0215801d7096af67f89f740f15da983c3b7b25b323fca9da74195f373b313b1`); dispatcher preflight sin inicializar MT5, sin capture/read activo, tareas intactas y 0/10 live. M2 conserva ownership; no hay promoción M3–6 concurrente.
- `M2-UTC-GATE-20261211` → en candidato aislado, LIVE usa dos muestras crecientes UTC locales; el gate MT5 valida API/procedencia UTC sin depender de ticks del bróker. 35 pruebas focales, regresión completa combinada 346 pass + 1 warning; runtime/tareas sin cambios.

### Gate de certificación UTC del candidato M3–M6 (2026-12-11)

```mermaid
flowchart LR
  UTCAPI["MetaTrader5 Python rates API — UTC raw"] -->|sin offset aplicado| CertGate["session_certification: capture_clock_utc"]
  SystemUTC["Muestras crecientes de reloj UTC local"] -->|frescura de captura LIVE| CertGate
  ClosedM15["M15 finalizada exactamente en cutoff"] -->|frescura/causalidad conservadas| CertGate
  TickDiag["Ticks del bróker, diagnóstico opcional"] -.->|no son requisito de UTC| CertGate
  CertGate -->|no sustituye evidencia operativa| NoLive["Fixtures no cuentan como sesiones LIVE M2"]
```

- Cambios aislados en `tools/london/session_certification.py`, `tools/london/run_daily.py` y su test: 35 pruebas de certificación/semántica pass; `git diff --check` limpio. Sin conexión MT5, captura, publicación ni despliegue.
- ICT3-M2-M3M6-UNIFIED-CANDIDATE-20261211 → fix Dukascopy integrado en candidato, SHA verificado; full pytest 349 pass + 1 warning, sin runtime/tareas.
- ICT3-PREFLIGHT-20261211 → M2 informa cuatro tareas Ready/Enabled, sin captura activa; latest remoto sin cambios; 8766 sin listener/API health rechazado. No iniciar servidor ni despliegue hasta health/worker/revisión/feed/guard PASS.
- M2-HEALTH-GATE-20261211 → M2 reporta circuit open, worker null, identity mismatch y MT5ConnectionError; no reinicio. Health/deployment siguen NO PASS; artefactos status/log fuera de checkout.
- M2-HEALTH-LOG-VERIFIED-20261211 → status/log directamente leídos: CIRCUIT_OPEN, worker null, observe-only, MT5ConnectionError, 3 recovery fails; evento 08:57Z corresponde 03:57 Ecuador. Sin reinicio/reconnect.
- M2-FEED-PREFLIGHT-20261211 → terminal MT5 existente conectó en lectura; 31/31 símbolos enrutados a MT5 con tick, sin acceso a login/saldo/OHLC; shutdown al salir. HTTP health sigue circuit open/worker null, sin deployment.
- M2-ENGINE-PREFLIGHT-20261211 → task Python/CWD cargó los cinco módulos del pin f453bf2 y perfil D1/H4/H1/M15 sin MT5 initialize/capture; preflight offline, 0 live credit, circuit open.

### Cierre especializado M3–M6 — 2026-12-14

- ICT3-M3-M6-20261211 → revisión GPT-6 Luna medium: M3 tests test_ohlc_capture_render.py, test_bar_semantics.py, test_no_lookahead.py: 34 passed; contrato D1/H4/H1/M15 y cuatro charts consistente en software, sin captura real certificada.
- ICT3-M3-M6-20261211 → M4/B4: archivo principal 0/1.032; copia de exporter coincidente con hash sin historial Git ni recibo vinculado al paquete; calendario MetaQuotes-Demo versionado para gaps D1/H4 pendiente. EURUSD separado es fixture UTC únicamente.
- ICT3-M3-M6-20261211 → M5: test_ict3_m5_engine_replay.py 4 passed con fixture sintético causal; no mercado/replay estratégico; adaptador legacy M5/M1 rechazado.
- ICT3-M3-M6-20261211 → M6: 18 pruebas offline y Node source-transition pass; aviso único, dedupe persistente, serie anterior etiquetada histórica durante warm-up. No prueba cambio real de feed.
- ICT3-M3-M6-20261211 → objetivo PARTIAL; faltan recibo exportación, calendario versionado, evidencia live M2 y captura autorizada concordante motor→sidecars→manifest→4 charts, más gates de release.
- **Actualización del plan:** en este candidato aislado ICT-06 y ICT-07 pasan de PENDING/BLOCKED a PARTIAL para reflejar implementación y pruebas offline; la aceptación operacional queda explícitamente pendiente de captura OHLC real certificada y charts 4/4 cotejados con esa captura. No se modificó el plan de producción/base.
- ICT3-M3-M6-20261211 → regresión completa repetida 2026-12-14: 349 passed, 1 warning con ICT2 f453bf2 enlazado temporalmente desde el checkout esperado; junction retirado. Montaje inicial contra checkout distinto del mismo commit falló en guardas de ruta y no alteró el código.