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
  ValidationToday["VALIDATION-20261208"]
  PullRequest["PR #2\nfusionado en main"]
  Integration["consolidate/ict3-integral-20261207\nIN_PROGRESS"]
  Account["MT5 autorizado\nidentidad y DEMO verificados en recovery"]
  Data["Históricos MT5\nintegridad verificada, origen pendiente"]
  London["Londres local\n28/33; cinco símbolos no disponibles"]
  LondonManifest["snapshot_global excluye su propio tamaño\ny manifiesto conserva el conteo completo"]
  BundleIntegrity["Bundle Londres inmutable\nrun_log + extras manifestados"]
  SymbolResolution["Resolución MT5 estricta\ncanónico -> broker verificado"]
  LiveClock["Reloj vivo same-date\nLIVE_TICK_VERIFIED_SAME_DATE"]
  Privacy["Evidencia histórica\nID DEMO sin enmascarar"]
  ICT2["motor_smc/fuentes/ict2 @ f453bf2"]
  ICT2Identity["ICT2: HEAD, manifiesto y hashes"]
  Lifecycle["Supervisor 8766\nlifecycle + weekly shutdown"]
  Desktop["Windows launcher\nfocus/maximize"]
  Canonical["docs/specs/ict3_master/"]
  M15["Perfil D1/H4/H1/M15"]
  Weekly["Informes semanales documentales"]
  Recovery["Recuperación histórica\nsolo local"]
  PublishedEvidence["Evidencia 08-12\n31/33 en rama remota"]
  NewYork["Nueva York local 2026-12-08\nPARTIAL 31/33\nno publicable"]

  Agents -->|lee| Rules
  Agents -->|busca y guarda handoff| Engram
  Agents -->|verifica afirmaciones contra| Evidence
  Agents -->|actualiza| Source
  Agents -->|registra cierre| Log
  Validation -->|registra evidencia| Log
  Validation -->|contrasta| Evidence
  Validation -->|ejecuta suites con| ICT2
  ValidationToday -->|registra evidencia| Log
  ValidationToday -->|contrasta| Evidence
  ICT2Identity -->|verifica checkout e imports| ICT2
  Lifecycle -->|mantiene observe-only y token local| Evidence
  Lifecycle -->|controla worker único en| Desktop
  Desktop -->|conserva política de ventana| Evidence
  PullRequest -->|fusionado antes de| Integration
  Integration -->|incluye c70e65b| Lifecycle
  Integration -->|requiere validación operacional| Evidence
  Account -->|bloquea consumo y publicaciones nuevas| Evidence
  Data -->|requiere atribución de origen| Account
  London -->|requiere cuenta y reloj verificables| Account
  SymbolResolution -->|conserva nombres públicos y valida alias| London
  LiveClock -->|autoriza solo recuperación de su fecha UTC| Recovery
  LiveClock -->|usa evidencia| Account
  Privacy -->|requiere saneamiento aprobado| Evidence
  Recovery -->|verifica identidad y modo DEMO antes de leer| Account
  Recovery -->|no publica ni actualiza latest| London
  Recovery -->|publica evidencia parcial sin latest| PublishedEvidence
  BundleIntegrity -->|protege hashes, tamaños y cobertura física| Recovery
  LondonManifest -->|explica auto-inclusión sin alterar hashes| BundleIntegrity
  Recovery -->|recupera apertura 08:00-08:15 en ruta única| NewYork
  NewYork -->|conserva etiquetas canónicas y usa alias verificados| SymbolResolution
  NewYork -->|requiere corte causal y prueba M15 exacta| LiveClock
  NewYork -->|mantiene UKOUSD y USOUSD no disponibles sin adivinar| Evidence
  Source -->|update cuando esté permitido| Graphify
  Canonical -->|describe| M15
  Canonical -->|cita| Evidence
  Weekly -->|resume sin alterar fuentes| Log
  Weekly -.->|estado de automatización debe verificarse| Evidence
```

## Nodos vigentes

| Nodo | Autoridad | Relaciones |
| --- | --- | --- |
| `ENGRAM-CLOUD` | Memoria compartida activa por OAuth. | Contexto entre sesiones y handoffs; no sustituye evidencia local. |
| `AI-GRAPH-SOURCE` | `docs/AI_MEMORY_GRAPH.md`. | Fuente de relaciones para Graphify y actualización por tarea. |
| `AI-LOG` | `docs/ict3/BITACORA_IA.md`. | Registra cierres, evidencia, bloqueos y siguientes pasos. |
| `ICT3-CANONICAL-DOCS` | `docs/specs/ict3_master/`. | Centraliza arquitectura, estado, datos, dependencias, detectores y especificación. |
| `M15-ONLY-PROFILE` | `ict.py`, `ict3_oos.py`, `diario.py` y tests del flujo activo. | D1/H4/H1/M15; OOS y las API chart/market rechazan marcos inferiores. La cobertura de todos los flujos y la operación live siguen pendientes. |
| `OBSERVE-ONLY` | `ict3_contract.py` y payload ICT3. | `mode=OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`. No constituye autorización de trading. |
| `WEEKLY-DOC-REPORT` | Bitácora y reportes semanales. | Puede resumir implementación, verificación y operación por separado. Su calendario o ID debe comprobarse antes de llamarlo activo. |
| `ICT2-PINNED` | `motor_smc/fuentes/ict2`, HEAD `f453bf2a9d35997cec774048a7ead25237399ac9`. | Runtime externo presente y fijado en el árbol validado. |
| `ICT2-INTEGRITY` | `ict.py`, `motor_smc/fuentes/ict2_integrity/` y `test_engine_identity.py`. | Valida revisión, inventario y hashes, y carga módulos ICT2 desde bytes fuente verificados; el empaquetado sin Git exige un modo explícito separado. |
| `VALIDATION-20261207` | `docs/ict3/BITACORA_IA.md`, validación integral del diff no comprometido. | `pytest -q`: 222/222; `unittest discover -v`: 186/186; compileall, `node --check app.js` y `git diff --check`: PASS. Sin fallos ni skips; una advertencia no fatal de Pandas4 en ICT2. |
| `VALIDATION-20261208` | `docs/ict3/BITACORA_IA.md`, regresión posterior a recuperación local. | Suite focal actual: 58 passed. Suite completa actual: 375 passed, 7 skipped; 192/192 archivos físicos no manifiesto coinciden en cobertura, tamaño y SHA-256; `run_log.json` queda manifestado antes del build. |
| `ICT3-SERVER-LIFECYCLE` | `server_lifecycle.py`, `smc.py`, scripts Windows bajo `tools/`. | Supervisor autenticado, un worker en 8766, health poll, restart/recovery/circuit breaker, backup/rollback que cubre frontend y herramientas, cierre semanal y compatibilidad con el token Bearer propietario. |
| `ICT3-DESKTOP-LAUNCHER` | `tools/ict3_open_app.py` y `register_ict3_desktop.ps1`. | Reutiliza una ventana propia, la restaura/maximiza y evita un segundo lanzador concurrente. |
| `PR-ICT3-CONSOLIDATION-2` | Pull request `vjack666/SMC3.0#2`. | Fusionado en `main` `3932348`; la rama del supervisor no tiene PR propio. |
| `ICT3-INTEGRAL-20261207` | Rama local `consolidate/ict3-integral-20261207`. | Creada desde `c70e65b`, que incluye `3932348` y el supervisor. La consolidación general y la publicación de su PR siguen pendientes. |
| `MT5-AUTHORIZED-ACCOUNT` | Perfil privado del monitor y validación de `diario.py`. | La recuperación local verificó identidad y modo DEMO antes de leer; `diario.py` falla de forma cerrada ante cambios de identidad o conexión. No almacenar identificadores privados. |
| `MT5-HISTORICAL-DATA` | Manifiestos y ocho CSV de la rama de reproducibilidad. | Tamaños y hashes coinciden; identidad de origen y cobertura completa no están demostradas. |
| `HISTORICAL-ACCOUNT-ID-EXPOSURE` | Evidencias de `auditorias/run_20261204T122526Z/` y `SMC3.0-ict3-m15-isolated/ICT3_M15_INTEGRATION_AUDIT.md`. | Un identificador DEMO sin enmascarar aparece en tres ubicaciones; no se confirmó credencial ni publicación externa. Preservar originales y no republicar antes de aprobar saneamiento. |
| `LONDON-PUBLICATION` | `tools/london/publication_guard.py` y exportador. | Publicación y flujo normal siguen bloqueados. La recuperación verificada del 08-12 obtuvo 31/33 símbolos; solo `UKOUSD` y `USOUSD` siguen sin equivalente de broker verificado. No se modificó `latest` y los 124 estados disponibles permanecen parciales por la ventana histórica solicitada. |
| `LONDON-LOCAL-RECOVERY` | `tools/london/run_daily.py`, `diario.py`, `motor_smc/instrumentos.py` y pruebas Londres. | Exige perfil DEMO, `--no-publish`, fecha y offset explícitos, reloj vivo del mismo día UTC y carpeta única. Ejecuta invariantes antes de `build_bundle`; `run_log.json`, frescura y metadata se incluyen en `extra_files`, por lo que el manifiesto los protege antes de escribir. El intento nuevo `local_recovery_7fe9c288ae2e457296e8ea808a177101` validó 192/192 archivos y no se publicó. |
| `ICT3-REPORTS-20261208` | Rama `reports/ict3-partial-20261208`, commit `25ec6a3`. | Londres y Nueva York 08-12 publicados como evidencia no canónica 31/33; `latest.json` sin cambios. Nueva York conserva `PARTIAL/publishable=false`; no se crearon órdenes. El formulario de PR no fue enviado. |
| `LONDON-MANIFEST-SELF-TOTALS` | `tools/london/export_london.py` y `tools/london/tests/test_local_recovery.py`. | `snapshot_global.md` declara que sus totales excluyen su propio archivo y distingue el conteo completo de entradas del manifiesto. La recuperación `local_recovery_e6244f7d9f2c4272aa542a07cbd378c0` verificó 192/192: 191 archivos no propios, 22,320,778 bytes antes de auto-inclusión, más 2,718 bytes del informe, total 22,323,496 bytes. |
| `NEWYORK-LOCAL-RECOVERY` | `tools/ny/` y `reports/ict3_newyork/snapshots/2026-12-08/local_recovery_45a9dd6415eb4bf781effdf437b87a67/`. | Recuperación local exclusiva: 33 solicitados, 31 exportados, prueba M15 exacta 08:00-08:15 para los disponibles, `UKOUSD`/`USOUSD` explícitamente ausentes. Resultado `PARTIAL`, `publishable=false`; no mutó `latest.json`. Cuenta DEMO y reloj vivo same-date con offset 7200 s se verificaron antes de mercado. |
| `MT5-SYMBOL-RESOLUTION` | `motor_smc/instrumentos.py`, `ict.py` y `tools/london/freshness.py`. | Conserva nombres canónicos en reportes. Solo acepta `GER30 -> DE40`, `NDX100 -> USTEC` y `SPX500 -> US500` con descripción exacta, símbolo no personalizado y sin expiración; los ausentes son `SYMBOL_MISSING` y no se adivinan. |

## Relaciones de arquitectura

- `diario.py` aporta lecturas MT5 cerradas.
- `ict.py` fija el perfil D1/H4/H1/M15, el corte causal y el payload.
- `ict3_link.py` conserva la identidad causal del POI y la máquina de estados.
- `ict3_contract.py` publica y valida los invariantes observe-only.
- `server_lifecycle.py` es el único propietario previsto del listener 8766;
  `abrir-smc.cmd` y `monitor_8766.pyw` delegan a ese supervisor y no inician
  `smc.py` directamente.
- `ict3_confirm.py` conserva compatibilidad histórica M5/M1, pero el productor
  M15 activo no la usa para confirmar.
- `ict3_oos.py` mantiene cobertura sintética y real pendiente; sus entradas OOS
  rechazan marcos fuera de D1/H4/H1/M15 mediante pruebas focalizadas.

## Frescura

Graphify `update .` regeneró el índice de código el 2026-12-08 con código de
salida 0 usando el binario del checkout vecino
`SMC3.0\.venv\Scripts\graphify.exe`: 1166 nodos, 2973 aristas y 60 comunidades.
La extracción semántica de documentación no se realizó con ese comando. La allowlist
admite únicamente `AGENTS.md`, el grafo fuente, el contrato de memoria y la
bitácora entre los documentos del proyecto; no incluye `data/`, `datasets/`,
`logs/`, runtime ni auditorías históricas. El grafo fuente debe mantenerse
actualizado y el índice regenerarse según las capacidades disponibles.
Los conteos de otras ramas o chats no se tratan como estado actual.
