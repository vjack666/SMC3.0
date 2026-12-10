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
  Canonical["docs/specs/ict3_master/"]
  M15["Perfil D1/H4/H1/M15"]
  Weekly["Informes semanales documentales"]

  Agents -->|lee| Rules
  Agents -->|busca y guarda handoff| Engram
  Agents -->|verifica afirmaciones contra| Evidence
  Agents -->|actualiza| Source
  Agents -->|registra cierre| Log
  Validation -->|registra evidencia| Log
  Validation -->|contrasta| Evidence
  Validation -->|ejecuta suites con| ICT2
  PullRequest -->|integrable sin conflictos hacia| Validation
  PullRequest -->|sin checks remotos registrados| Evidence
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
| `M15-ONLY-PROFILE` | `ict.py`, `ict3_contract.py` y tests del flujo activo. | D1/H4/H1/M15; M15 observa ruptura, POI y retest. M5/M1 no se solicitan en el flujo M15 activo. |
| `OBSERVE-ONLY` | `ict3_contract.py` y payload ICT3. | `mode=OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`. No constituye autorización de trading. |
| `WEEKLY-DOC-REPORT` | Bitácora y reportes semanales. | Puede resumir implementación, verificación y operación por separado. Su calendario o ID debe comprobarse antes de llamarlo activo. |
| `ICT2-PINNED` | `motor_smc/fuentes/ict2`, HEAD `f453bf2a9d35997cec774048a7ead25237399ac9`. | Runtime externo presente y fijado en el árbol validado. |
| `VALIDATION-20261207` | `docs/ict3/BITACORA_IA.md`, validación integral del diff no comprometido. | `pytest -q`: 222/222; `unittest discover -v`: 186/186; compileall, `node --check app.js` y `git diff --check`: PASS. Sin fallos ni skips; una advertencia no fatal de Pandas4 en ICT2. |
| `PR-ICT3-CONSOLIDATION-2` | Pull request `vjack666/SMC3.0#2`. | Abierto contra `main`, `mergeable_state=clean`; no se ha fusionado. El primer HEAD `108ce21` no tenía workflow en `main`/HEAD y recibió cero checks. El corte siguiente añade `.github/workflows/ict3-validation.yml` para PR/push a `main` con ICT2 fijado y suites completas. |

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

### Módulo 2 — integración de Dukascopy (2026-12-10)

- `SESSION-PIPELINE` (`tools/london/run_daily.py`) captura Londres y Nueva York y delega los símbolos en `PROVIDER-ROUTING`.
- `DUKASCOPY-SESSION` (`tools/london/dukascopy_session.py`) consume el dataset existente y las capturas UTC recientes, valida hashes, conteos y coherencia, y pasa velas al motor ICT fijado.
- `SESSION-CERTIFICATION` exige hashes/archivos/pruebas de proveedor y el exportador usa offsets por proveedor.
- Estado de esta rama: `IMPLEMENTED_PARTIAL`; faltaban medir el rendimiento del motor, ventanas operativas, publicación remota y recurrencia 10/10.

- Evidencia nueva 2026-12-10: `DUKASCOPY-SESSION` consulta el feed vivo para ambos petroleros y cuatro marcos; el motor ICT real completó 8/8 análisis offline sobre la misma ventana nativa de 551 filas por marco. D1 actual vacío queda indicado por un marcador UTC cuyo OHLC el propio motor descarta. Revisión reciente de histórico/actual se resuelve a favor de bytes actuales y queda auditada por hashes. Diagnóstico real 8/8 series + motor tomó 31,4 s fuera de ventana canónica. Suites focalizadas 49/49. Capturas nuevas usan UUID por intento y un retry con bundle canónico existente no recaptura.
- Este resultado no demuestra cobertura completa de los 33 símbolos en una sesión, lectura/publicación remota ni recurrencia 10/10. Estado de M2 permanece `IMPLEMENTED_PARTIAL`; no habilitar publicación/Actions hasta retirar el bloqueo.

- Evidencia de integración NY en el worktree M2 (2026-12-10): `tools/ny/run_daily.py` delega `newyork_0815` al runner compartido; `provider_routing.py` y `capture_evidence` seleccionan el proveedor por símbolo, incluyendo los dos petroleros Dukascopy para cualquier ventana configurada. Las pruebas NY cubren el contrato de la fachada/schedule y fail-closed, pero no representan una captura MT5+feed en vivo.
- Límite de integración: el worktree aislado no contiene `data/cuenta.json`; no se copiaron credenciales ni se creó bundle integral. PR #3 remoto permanece en HEAD histórico; el merge `ed9f4a3` solo existe en el checkout local hermano. Ambos bloques se mantienen `IMPLEMENTED_PARTIAL` hasta capturas, lectura/publicación remotas y recurrencia 10/10.
