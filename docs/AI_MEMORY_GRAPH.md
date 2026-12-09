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
  Lifecycle["Supervisor 8766\nlifecycle + weekly shutdown"]
  Desktop["Windows launcher\nfocus/maximize"]
  Canonical["docs/specs/ict3_master/"]
  M15["Perfil D1/H4/H1/M15"]
  Weekly["Informes semanales documentales"]
  Sessions["Publicación Londres/NY · D1/H4/H1/M15"]
  Duka["Dukascopy Brent/WTI · lector UTC + ICT offline"]
  Radar["Watchlist + FVG + cuatro gráficos OHLC"]
  History["Archivo 2y · integridad PASS / replay INELIGIBLE"]
  Operations["Servidor 8766 · OFFLINE / tareas habilitadas"]

  Agents -->|lee| Rules
  Agents -->|busca y guarda handoff| Engram
  Agents -->|verifica afirmaciones contra| Evidence
  Agents -->|actualiza| Source
  Agents -->|registra cierre| Log
  Validation -->|registra evidencia| Log
  Validation -->|contrasta| Evidence
  Validation -->|ejecuta suites con| ICT2
  Lifecycle -->|mantiene observe-only y token local| Evidence
  Lifecycle -->|controla worker único en| Desktop
  Desktop -->|conserva política de ventana| Evidence
  PullRequest -->|integrable sin conflictos hacia| Validation
  PullRequest -->|sin checks remotos registrados| Evidence
  Source -->|update cuando esté permitido| Graphify
  Canonical -->|describe| M15
  Canonical -->|cita| Evidence
  Weekly -->|resume sin alterar fuentes| Log
  Weekly -.->|estado de automatización debe verificarse| Evidence
  Sessions -->|usa rutas por proveedor y cortes| Duka
  Sessions -->|emite snapshot tras validación| Evidence
  Duka -->|emite D1/H4/H1/M15 verificados al corte| Sessions
  Radar -->|usa continuidad causal M15| M15
  History -->|califica cobertura y velas abiertas| Evidence
  Operations -->|no certificado; estado real prevalece| Evidence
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
| `ICT3-SERVER-LIFECYCLE` | `server_lifecycle.py`, `smc.py`, scripts Windows bajo `tools/`. | Supervisor autenticado, un worker en 8766, health poll, restart/recovery/circuit breaker, backup/rollback que cubre frontend y herramientas, cierre semanal y compatibilidad con el token Bearer propietario. |
| `ICT3-DESKTOP-LAUNCHER` | `tools/ict3_open_app.py` y `register_ict3_desktop.ps1`. | Reutiliza una ventana propia, la restaura/maximiza y evita un segundo lanzador concurrente. |
| `PR-ICT3-CONSOLIDATION-2` | Pull request `vjack666/SMC3.0#2`. | Abierto contra `main`, `mergeable_state=clean`; no se ha fusionado. El primer HEAD `108ce21` no tenía workflow en `main`/HEAD y recibió cero checks. El corte siguiente añade `.github/workflows/ict3-validation.yml` para PR/push a `main` con ICT2 fijado y suites completas. |
| `ICT3-SESSION-PIPELINE` | `tools/london/run_daily.py`, `dukascopy_ict.py`, `dukascopy_session.py`, commits `77e7cf8`, `8e061f0`, `c7d9fcf`. | El sondeo real de solo lectura 2026-12-09 entregó H4/H1/M15 para UKOUSD y USOUSD; D1 vacío. El motor produce cuatro marcos con historial D1 cerrado + marcador UTC sin precios y el informe queda `PARTIAL`. Suite integral actual: 409 aprobadas, 1 omitida. Falta captura controlada y promoción. |
| `ICT3-RADAR-MULTICHART` | `watchlist.py`, `fvg_context.py`, `ict3_link.py`, `multi_chart.js`, commits `642c5fe`, `ed976a9`. | Radar causal M15/FVG, cuatro gráficos OHLC D1/H4/H1/M15; pruebas focales pasan. No demuestra servidor operativo. |
| `ICT3-HISTORY-CERT` | `tools/verify_ict3_history.py`, manifiesto del archivo existente. | Integridad PASS; cobertura PARTIAL; replay INELIGIBLE por dos velas H4 abiertas. Offset/calendario MT5 y atribución original Dukascopy no verificados. |
| `ICT3-WINDOWS-OPS-20261209` | `server_lifecycle.py status`, `diario.verify_account`, cinco sondeos de salud, asiento 17:38 GYE. | Servicio actual RUNNING/HEALTHY en 127.0.0.1:8766, worker listo, revisión coincidente, MT5 conectado a DEMO, modo `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`. La puerta estaba fallando por `$home` (alias reservado PowerShell); tras renombrar a `$pythonHome`, `-CheckOnly` y el inicio devuelven 0. Tarea supervisor y reconciliación siguen habilitadas; su último resultado anterior (1/0) no se cambió. Reinicio/logon y recuperación/rollback aún sin observar. |
| `ICT3-INTEGRATION-REGRESSION-20261209` | `docs/ict3/BITACORA_IA.md`, asiento 15:13 GYE. | Suite integral: 409 passed, 1 skipped, una advertencia heredada Pandas4. Las expectativas legadas fueron reconciliadas con el contrato actual. M6 está verificado offline, no operacional por M1/M2 y datos históricos parciales. |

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
- `ict3_oos.py` mantiene cobertura sintética y real pendiente. Solo acepta
  D1/H4/H1/M15; inventario, cobertura común y cobertura pendiente rechazan M1/M5.
  La suite OOS valida también que los iteradores de marcos se preservan.

## Frescura

Graphify `update .` se ejecutó el 2026-12-07 con código de salida 0 usando el
binario del checkout vecino `SMC3.0\.venv\Scripts\graphify.exe`. La allowlist
admite únicamente `AGENTS.md`, el grafo fuente, el contrato de memoria y la
bitácora entre los documentos del proyecto; no incluye `data/`, `datasets/`,
`logs/`, runtime ni auditorías históricas. El índice resultante debe
regenerarse y verificarse después de cada cambio de esos cuatro documentos.
Los conteos de otras ramas o chats no se tratan como estado actual.
