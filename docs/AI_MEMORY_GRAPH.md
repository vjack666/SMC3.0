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
  London["Snapshot Londres 08:15"]
  LondonTasks["Tareas Windows BST/GMT"]
  LondonAudit["Auditoría snapshot 2026-12-08"]
  HistoryArchive["Archivo histórico MT5/Dukascopy 2 años"]
  LondonReplay["Replay Londres 2026-12-07"]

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
  LondonTasks -->|ejecutan| London
  London -->|valida y publica solo tras aprobar| Evidence
  LondonAudit -->|registra cobertura y estado de entrega| Log
  LondonAudit -->|contrasta manifest, hashes y feed| Evidence
  HistoryArchive -->|conserva velas con proveedor y reloj explícitos| Evidence
  LondonReplay -->|reconstrucción validada sin publicar| London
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

Graphify `update .` se ejecutó el 2026-12-08 con código de salida 0 desde el
binario del checkout actual: 899 nodos, 2.178 aristas y 54 comunidades. El
segundo update, tras editar la documentación, no cambió la topología; el CLI
local solo refresca el grafo de código. La actualización semántica de Markdown
requiere `/graphify --update` en el asistente, que no está disponible en esta
sesión. El grafo fuente y la bitácora sí quedaron actualizados. La allowlist
mantiene fuera `data/`, `datasets/`, `logs/`, runtime y auditorías históricas.
Los conteos de otras ramas o chats no se tratan como estado actual.

Tras registrar la auditoría de tareas del 2026-12-08, `graphify update .`
volvió a terminar con código 0: grafo de código actualizado a 900 nodos,
2.179 aristas y 63 comunidades. La extracción semántica de Markdown sigue
requiriendo `/graphify --update` en el asistente y no se declara regenerada.

## Snapshot de Londres

- Fuente: tools/london/run_daily.py, tools/london/export_london.py y
  tools/london/publish_london.py. El corte es 08:15 Europe/London; las tareas
  locales disparan a 02:20 BST o 03:20 GMT en America/Guayaquil.
- Perfil activo: MetaQuotes-Demo. El catálogo usa DE40, USTEC y US500 para los
  índices compatibles. El feed no ofrece UKOUSD ni USOUSD; la captura reporta
  esas ausencias explícitamente.
- Evidencia del 2026-12-08: 33 símbolos contabilizados, 31 exportados, 2 no
  disponibles; 190/190 hashes del manifest verificados; 37 invariantes PASS.
  Prueba local sin publicación. latest.json conserva 2026-12-02; la verificación
  remota de esa última publicación pasó con 203 archivos.
- La rama local main está alineada con la rama remota. El commit del intento
  incompleto se conserva solo en una rama local de respaldo y no se publicó.
- El Programador tenía una tarea compuesta `ICT3_Londres_0815` además del par
  canónico. El 2026-12-08 se deshabilitó la compuesta; permanecen habilitadas
  `ICT3_Londres_0815_BST` (02:20) y `_GMT` (03:20), que crea el instalador.
  No se crearon tareas. La tarea 08:30 y el monitor de publicaciones de las
  09:00 se conservaron porque son procesos separados.
- El log del disparo GMT del 2026-12-08 muestra `export FAIL`, 4 archivos y
  `no se publica`. Una ejecución local posterior produjo 190 archivos de
  manifiesto, validación 9/9 y 37 invariantes PASS, pero usó `--no-publish`.
  `latest.json` sigue en 2026-12-02; el envío automático tras el arreglo aún
  requiere observar el próximo disparo y su verificación remota.
- El canal Operational del Programador de tareas está deshabilitado; no hay
  eventos detallados para reconstruir el error de exportación inicial. La
  fuente del instalador y el runbook define el par BST/GMT como canónico.
- Verificación actual: servicio Schedule en ejecución; ambas tareas usan
  inicio interactivo y próxima ventana 2026-12-09 02:20/03:20 GYE. La conexión
  MT5 coincide con el diario MetaQuotes-Demo y modo DEMO. Una publicación nueva
  sigue sin observarse; el PC/sesión MT5 debe estar disponible a la hora.

## RBNZ y cruces NZD — 2026-12-09

- `RBNZ-OCR-20261209` → el comunicado oficial informa un alza de 25 pb a 3,00%;
  nuevas alzas son probables si la inflación evoluciona según la proyección,
  con tiempo y magnitud dependientes del panorama de inflación.
- `ICT3-LONDON-NZD-20261209-0815` → captura publicada con offset MT5 de 7200 s
  y corte real 08:15 UTC; pares presentes EURNZD, GBPNZD, NZDCAD, NZDCHF,
  NZDJPY y NZDUSD. Sus relaciones técnicas están documentadas en
  `reports/ict3_london/snapshots/2026-12-09/london_0815/instruments/*`.
- El sesgo direccional de cinco de seis pares era compatible con NZD más fuerte,
  pero los seis seguían `WAIT_CONTEXT`. NZDUSD era alcista en D1/H4/H1/M15 con
  `long_in_premium`; la ruptura de PDH del 9-dic terminó con POI invalidado.
  NZDCAD y GBPNZD también muestran POI invalidado; NZDCHF seguía en retesteo y
  NZDJPY no tenía POI causal.
- El snapshot expone estados/zonas y eventos MT5, no OHLC completos; el feed es
  `PARTIAL_FEED` para los marcos consultados. Coincidencia temporal con OCR o
  rueda de prensa no prueba causalidad ni permite estimar reacción completa.
- Relación: el resultado macro puede apoyar un sesgo NZD como contexto, mientras
  las rupturas de liquidez/POI de ICT3 determinan si la estructura queda validada;
  en este corte no hay entrada autorizada ni confirmación de persistencia.
- Graphify `update .` posterior a esta revisión terminó con código 0:
  902 nodos, 2.181 aristas y 63 comunidades. Se actualizó el grafo de código;
  la extracción semántica Markdown sigue requiriendo `/graphify --update`, no
  disponible en esta sesión, y no se declara regenerada.

## Archivo histórico y replay de Londres — 2026-12-09

- `datasets/ict3_history_2y_2024-12-09_2026-12-09/` → descarga de 132 series
  D1/H4/H1/M15: 31 símbolos de MetaQuotes-Demo y 2 sustitutos Dukascopy para
  UKOUSD/USOUSD. Se distribuyen en 3.284 CSV por año/mes/proveedor; 2.143.909
  filas, 194 MB y SHA-256 verificado sin discrepancias. MT5 conserva el reloj
  bruto del bróker; offset de referencia +7200 s del 09-dic no se extrapola a
  fechas anteriores. Los precios Dukascopy son bid y permanecen separados.
- Estado del archivo: `PARTIAL`. La descarga terminó, pero el MT5 tiene huecos
  de 48–55 días en los cuatro marcos de DE40, US30, US500 y USTEC, entre julio
  y septiembre de 2025. Se revisaron US30M, US500M y USTECH100M; tick/contrato
  y cierres distintos impiden sustituir con seguridad los símbolos canónicos.
  No se halló alias CFD de MT5 para Brent/WTI; WTI y USO disponibles son equity
  y ETF, no los CFD faltantes.
- Los seis cruces NZD presentes en MT5 tienen cobertura de dos años en los
  cuatro marcos, sin OHLC inválido ni timestamps duplicados; el salto M15 mayor
  es ~49 h, compatible con fin de semana. La causa de invalidaciones aún no se
  analizó.
- `reports/ict3_london/reconstructed/2026/12/07/london_0815/` → replay del
  lunes 07-dic desde histórico MT5 actual, validación PASS, 31 símbolos,
  desfase +7200 s tomado de la captura del 09-dic, no medido el 07-dic.
  El aviso `RECONSTRUCTION_NOTICE.json` marca que no es captura original;
  29 estados `WAIT_CONTEXT`, 2 `OBSERVABLE_SETUP`, ninguno con
  `entry_authorized=true`. `latest.json` no se cambió y no hubo publicación.
- El archivo de barras no repone capturas ICT3 originales de dos años. Para
  backfills de fechas lejanas se necesita el offset histórico del servidor y
  confirmar/salvar los intervalos sin datos de índices.


## Certificación del laboratorio Fase 0 — 2026-12-09

- `PHASE0-LAB-20261209` queda en `PARTIAL`: no hay entorno Codex Cloud accesible; las pruebas son de una copia Windows aislada del checkout `28d16fd`. El `main` remoto verificado es `5b2a882` (40 archivos Markdown por delante).
- `ICT2-PINNED` corresponde al repo Git independiente `f453bf2a9d35997cec774048a7ead25237399ac9`; la identidad está verificada, la operación en MT5 no.
- `OOS-M15-ONLY-GAP`: el ICT3 activo es D1/H4/H1/M15 y observe-only, pero `ict3_oos.py` aún admite M1/M5 en generación sintética, inventario y prefijos. El replay histórico puede solicitar CSV M5/M1 al llegar a `RETESTING_POI`.
- `MT5-DATA-CERT-PARTIAL`: 8/8 CSV del paquete publicado y 3.084/3.084 CSV del archivo local concuerdan con sus manifiestos; faltan normalización histórica a UTC y atribución independiente. El archivo local cubre 31/33 instrumentos y 124 series.
- `SESSION-PUBLISH-GATE-CONFLICT`: el `latest` de Londres del 2026-12-09 tiene PASS técnico con 31/33; PR #3 sigue abierto/no integrable y requiere cobertura completa. No equiparar instrumentos faltantes de MT5 con fuentes sustitutas.
- Orden de implementación tras cerrar la Fase 0: G1 ICT-01/02 (supervisor y catálogo dinámico) → G2 sesiones/publicación y NY → G3 OHLC/FVG/radar → G4 recurrencia/trazabilidad → G5 replay OOS. Evidencia y denominadores constan en la bitácora; no se enviaron órdenes ni se alteró producción.

- Handoff Engram: conv_eU2NUMKjD9VqCBBUncOaC. Graphify local: 906 nodos, 2.185 aristas, 61 comunidades; no se regenero la extraccion semantica Markdown.

- El archivo local añade 200 CSV Dukascopy (147.382 filas, 10.950.405 bytes), separados del feed MT5. Sumados a 3.084 CSV MT5 hay 3.284 CSV y 2.143.909 filas; la carpeta completa contiene 4.798 archivos/194.427.787 bytes. El total previo 194.420.536 no se pudo reproducir.

## Autoridad vigente — arquitectura y ejecución — 2026-12-09

Este bloque prevalece sobre estados históricos anteriores cuando describen decisiones o estado operativo distintos.

- **Plan maestro:** `docs/ict3/00_PLAN_TRABAJO_ICT3.md`. La Fase 0 ya se hizo; ejecutar módulos completos, sin reiniciar auditorías generales.
- **Universo/proveedores (decisión cerrada):** 33 instrumentos = 31 MetaTrader 5 + Brent/WTI desde Dukascopy. No volver a investigar símbolos equivalentes ni alternativas. La selección está cerrada; la integración operativa de Dukascopy en vivo todavía debe verificarse. El archivo local existente tiene 132 series, 3.284 CSV y 2.143.909 filas; no volver a descargarlo.
- **Temporalidades/safety:** solo D1/H4/H1/M15; sin M5/M1 en análisis, confirmación, seguimiento o replay. Solo lecturas desde la cuenta DEMO configurada y verificada. `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`, cero órdenes.
- **Módulo 1 (9-dic):** código del supervisor `c70e65b` integrado localmente y endurecido; branch de reversión `codex/rollback-module1-20261209`. Estado `PARTIAL/BLOCKED`: puerto 8766 no respondió; el arranque no pudo escribir `data/server-lifecycle/supervisor.log` (`PermissionError 13`) pese a ACL verificadas como seguras; la sesión también bloqueó escrituras de sondeo en `%LOCALAPPDATA%`. No se alteraron permisos. Programador de tareas no consultable; no afirmar cero duplicados ni schedule verificado.
- **Módulo 2:** siguiente módulo elegible para trabajo offline/aislado. Recuperar certificación de sesiones, PR #3 y lectura NY; no activar recurrencias hasta validar cortes y tareas instaladas.
- **Datos:** histórico existente solo requiere certificación de offset, huecos, calendario, procedencia, hashes, velas cerradas y restauración; no recrear el archivo.
- **Grafo local:** `graphify update .` actualiza el grafo de código cuando la sesión permite escritura. El estado semántico Markdown debe distinguirse y nunca declararse refrescado sin evidencia.

## Handoff Módulo 1 — 2026-12-09

- Engram: `conv_BpOya_Z9lXY0Bo_6Ropxh` registra estado parcial, pruebas, bloqueo operativo y continuación por Módulo 2.
- `.venv/Scripts/graphify.exe update .` terminó con código 0: 1.122 nodos, 2.833 aristas y 56 comunidades. Es evidencia de actualización del grafo de código; el CLI no extrae semántica Markdown y eso no se declara actualizado.

## Módulo 1 - cambio de runtime y ACL - 2026-12-09

- Commit aislado `a0a5cdc`: supervisor, logs, estados, backups y releases pasan a `runtime/ict3-server-lifecycle`. Los registros anteriores bajo `data/server-lifecycle` se preservan; la clave/estado anteriores sirven solo como compatibilidad y no se copian ni se cambia su ACL.
- Prueba focal repetida en checkout y worktree: 50 PASS / 5 SKIP; compilación y `git diff --check` pasaron. El supervisor no pudo iniciar: Windows denegó el cambio ACL con `icacls`; la ACL heredada contiene dos SID no resueltos con `Modify`, y la sesión bloquea la escritura en una carpeta creada con DACL estricta. El puerto 8766 sigue cerrado.
- No relajar ACL, guardar claves en una ruta no verificada, ni declarar launcher/tareas/recovery operativos. Inventario del Programador inaccesible. Módulo 1 `PARTIAL/BLOCKED`; continuar el trabajo aislado de módulos 2 y 4.
- Graphify reindexado después de estos cambios: 1.132 nodos, 2.867 aristas, 66 comunidades; el resultado cubre el grafo de código, no extracción semántica Markdown.

- 2026-12-09 cierre parcial (Codex/OpenCode): revisión completa de contratos/MD canónicos (AGENTS, CONTRATO_MEMORIA_IA, specs ict3_master, docs/ict3, docs/research). No se publicó código de producto. Reporte saneado publicado en rama dedicada `report/gpt-blockers-20261209` (commit `1f8b6a0`, base `origin/main 5b2a882`, sin PR a `main`). Ruta NY canónica verificada: `reports/ict3_newyork/latest.json` (existe, 2026-12-01 VALIDATED/PASS); `reports/ict3_ny/latest.json` incorrecta. Evidencia local: pytest 283 pass/7 skip/1 warning; unittest 201 OK/2 skip; node --check/compileall OK. ACL runtime OK/probe OK; fallo ACL histórico no reproducido. `server_lifecycle` actual: SUPERVISOR_OFFLINE/STALE_RECORD puerto 8766 cerrado (registro stale 2026-12-09T17:23:03Z, OBSERVE_ONLY_NO_ORDER, entry_authorized=false). Cambio local no publicado: `test_market_notices.py` símbolos `DE40/US500`. Engram save id 1 (`ict3/cierre/20261209-contratos-reporte-gpt`). Graphify código actualizado (1132 nodos/2865 aristas/67 comunidades); semántica Markdown no regenerada. Estado PARTIAL/BLOCKED (M1-M6 pendientes de certificación/cierre).
