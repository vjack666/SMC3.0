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


## Portabilidad ICT3 — 2026-12-11
- `ICT3-PROVIDER-PORTABILITY` → `tools/provider_symbol_resolver.py`: solo binding explícito y fingerprint contractual exacto habilitan descarga; sugerencias no autorizan uso.
- `ICT3-PROVIDER-PORTABILITY` → `docs/ict3/PORTABILIDAD_PROVEEDORES_Y_SIMBOLOS.md`: onboarding portable y bloqueo ante campos ausentes/ambiguos.
- `ICT3-PROVIDER-PORTABILITY` ⟂ checkout principal/runtime: prototipo aislado; MT5 tiene descubrimiento conectado al colector, mientras nuevos proveedores requieren adaptador y bindings revisados.

- `ICT3-PROVIDER-PORTABILITY` → `tools/provider_symbol_registry.example.json`: alias y frases solo sugieren; no hay binding aprobado por defecto.

- `ICT3-PROVIDER-PORTABILITY` → `tools/provider_preflight.py` + `tools/provider_inventory.schema.json`: adaptadores de cualquier fuente normalizan inventario; solo fingerprints contractuales aprobados autorizan bajar.

- `ICT3-PROVIDER-PORTABILITY` → `tools/provider_archive_two_years.py`: no llega a `copy_rates_range` si el inventario del proveedor/servidor no coincide con los bindings contractuales revisados; informe preflight fuera del archivo inmutable.
- `ICT3-PROVIDER-PORTABILITY` → `tools/provider_symbol_registry_metaquotes_demo.json`: 31 bindings observados MetaQuotes-Demo; no se aplican a otros servidores.
- `ICT3-PROVIDER-PORTABILITY` → `tools/provider_archive_two_years.py`: servidor inesperado genera recibo y `BLOCKED_REVIEW` antes de descarga; `--resume` bloquea si cambian el rango, la configuración del proveedor o el registro de símbolos.
- `ICT3-PROVIDER-PORTABILITY` → `docs/ict3/BITACORA_IA.md`: API simulada verificó servidor distinto (cero llamadas a `copy_rates_range`) y bloqueo de reanudación por cambio de fuente; sin consulta real ni descarga.
- `ICT3-PROVIDER-PORTABILITY` → `tools/tests/test_provider_symbol_resolver.py`: cambios de sufijo/prefijo y de proveedor/servidor se sugieren para revisión, sin autorizar descarga; contrato incompleto, ambiguo o distinto falla cerrado.
- `ICT3-PROVIDER-PORTABILITY` → `tools/provider_symbol_resolver.py`: prefijo/sufijo es una pista heurística; solo binding revisado, servidor exacto y fingerprint completo habilitan captura.
- `ICT3-PROVIDER-PORTABILITY` ⟂ adaptadores arbitrarios: el preflight es neutral al proveedor, pero cada API o formato requiere su adaptador de inventario y barras; solo MT5 está integrado en el colector actual y Dukascopy conserva su ruta Brent/WTI.
- `ICT3-M3-CAUSAL-VERIFY` → `ict.py` + `test_ict3_link.py`: `ICT3_ICT2_SOURCE` permite ubicar el motor fijado en otra instalación; el loader comprueba la revisión completa `f453bf2a9d35997cec774048a7ead25237399ac9`.
- `ICT3-M3-CAUSAL-VERIFY` → `test_ict3_causality.py`, `test_ict3_cutoff_asof.py`, `test_ict3_replay_causal.py`: suite aislada 158 PASS; prueba causalidad/cutoff sintético, no operación viva ni radar/cuatro gráficas integrados.
- `ICT3-NEW-HISTORY-PORTABLE-V1` → `datasets/ict3_history_2y_2024-12-11_2026-12-11_portable_v1/manifest.json`: nueva adquisición aislada con 31/31 MetaQuotes-Demo y Dukascopy solo Brent/WTI; 3.284 CSV, 2.141.039 filas y caché bruto Dukascopy inventariado (1.512 ficheros); 16 huecos MT5 mantienen calidad `REVIEW_REQUIRED`.
- `ICT3-NEW-HISTORY-PORTABLE-V1` → `reports/provider_preflights/ict3_history_2y_2024-12-11_2026-12-11_portable_v1.json` + `.inventory.json`: identidad del proveedor, catálogo descubierto, hashes y binding de símbolos antes de descargar.
- `ICT3-NEW-HISTORY-PORTABLE-V1` → `tools/verify_ict3_history.py` + `reports/ict3_history_certification/portable_v1_verification.json`: verificador B4 reutilizado y ampliado para la extensión de columnas MT5; 23 fixtures PASS, archivo real 3.284/3.284 y caché 1.512/1.512 PASS; cobertura `PARTIAL`, replay UTC `UNVERIFIED`, 0 segmentos B4 aceptados.
- `ICT3-NEW-HISTORY-PORTABLE-V1` → MetaQuotes Python `copy_rates_range` UTC timestamp documentation; `SymbolInfoSessionTrade` only exposes weekly symbol/day-of-week sessions, not a dated historical calendar. UTC epoch basis supported; historical gap/session calendar still unresolved.
