# ICT 3.0 — Informe final de recuperación histórica

**Periodo:** 01/12/2026 → 10/12/2026 · **Sesiones:** Asia, Londres, Nueva York ·
**Zona:** America/Guayaquil (UTC-05:00) · **Modalidad:** replay histórico offline aislado.

## 1. Resultado ejecutivo

| Concepto | Resultado |
|---|---|
| Cortes esperados (días hábiles × 3 sesiones) | **24** (8 días × 3; fin de semana 05–06 dic excluido) |
| Originales válidos en producción (no tocados) | **6** (Londres 08:15 en 01/02/08/09; Londres 08:30 en 01; NY 08:15 en 01) |
| Artefactos de recuperación local previos (no canónicos) | **2** (Londres 08 dic, NY 08 dic) |
| Reconstrucciones completas (`HISTORICAL_REPLAY`) | **21** — todas validadas (`PASS`, SHA-256) |
| Recuperaciones parciales | **0** |
| Irrecuperables (`UNRECOVERABLE` / sin datos) | **3** (los 3 cortes del 10 dic) |
| Fallos estructurales de certificación | **0** |

**No se declara 100 % de recuperación.** Se logró **100 % de inventario contabilizado**
(24/24 cortes con estado asignado) y **87,5 % de recuperación efectiva** (21/24).
Los 3 cortes restantes no son fallos del motor ni del replay: es **ausencia de velas
en la fuente autorizada** (el archivo histórico termina el 09 dic).

## 2. Matriz final

| Fecha | Asia | Londres | Nueva York |
|-------|------|---------|------------|
| Mar. 1 dic | ✅ REPLAY | ✅ REPLAY | ✅ REPLAY |
| Mié. 2 dic | ✅ REPLAY | ✅ REPLAY | ✅ REPLAY |
| Jue. 3 dic | ✅ REPLAY | ✅ REPLAY | ✅ REPLAY |
| Vie. 4 dic | ✅ REPLAY | ✅ REPLAY | ✅ REPLAY |
| Sáb. 5 dic | — | — | — |
| Dom. 6 dic | — | — | — |
| Lun. 7 dic | ✅ REPLAY | ✅ REPLAY | ✅ REPLAY |
| Mar. 8 dic | ✅ REPLAY | ✅ REPLAY | ✅ REPLAY |
| Mié. 9 dic | ✅ REPLAY | ✅ REPLAY | ✅ REPLAY |
| Jue. 10 dic | ⛔ SIN DATOS | ⛔ SIN DATOS | ⛔ SIN DATOS |

✅ = `HISTORICAL_REPLAY` validado · ⛔ = `UNRECOVERABLE` (sin velas en archivo autorizado) · — = fin de semana.

## 3. Cobertura de instrumentos y temporalidades

- **33/33 instrumentos** por corte: 31 MT5 (26 forex, 4 índices, XAUUSD) + 2 Dukascopy
  (UKOUSD/Brent, USOUSD/WTI).
- **Temporalidades autorizadas:** D1 · H4 · H1 · M15. Sin M5/M1 (invariante del contrato).
- **Warm-up:** 551 velas por temporalidad antes del corte, desde el archivo local de 2 años.
- **Causalidad:** ventanas con vela terminal a cero y `closed_frame(..., cutoff)`; el motor
  solo ve información disponible en el instante histórico. Sin velas fabricadas ni sustituidas.

## 4. Certificación de fuentes y resultados de pruebas

- **Proveedores:** MT5 para 31 instrumentos (reloj bruto del bróker, offset +7200 s verificado);
  Dukascopy exclusivamente para Brent/WTI (UTC, alineado al reloj del motor con +7200 s).
- **Motor:** `ict.REVISION = f453bf2a9d35997cec774048a7ead25237399ac9`; contrato
  `schema_version = 0.2-research`, `mode = OBSERVE_ONLY_NO_ORDER`, `entry_authorized = false`.
- **Fidelidad:** el replay del 09 dic reprodujo el `snapshot_id` original
  `london0815_20261209_1796804100_ba6b12adc7`, idéntico al de producción.
- **Adaptador aislado:** un solo llamado al motor por símbolo, verificado byte-idéntico al
  enfoque fiel de 4 llamados (`test_optimized.py`, 4/4 temporalidades coincidentes).
  `include_sequence=True` altera únicamente el campo `sequence`; se usa `False` (comportamiento fiel).
- **Certificación:** 24 artefactos, 21 replay PASS, 3 `UNRECOVERABLE`, 0 FAIL estructurales;
  cada archivo verificado por SHA-256 normalizado LF (`CERTIFICACION.json`).

## 5. Discrepancias y bloqueos no resueltos

1. **Cortes del 10 dic (3):** el archivo autorizado `datasets/ict3_history_2y_...` termina en
   `2026-12-09T16:00` (reloj MT5) = `2026-12-09T14:00Z` real. Los cortes ya vencieron a la hora
   de la recuperación (~15:00Z del 10 dic) pero no existen velas. Clasificados
   `NO_SOURCE_DATA`; **se requiere autorización para adquisición de datos** del 10 dic
   (MT5/Dukascopy). Escalado conforme a la misión §9; no se fabricaron velas.
2. **Revisiones históricas del motor:** no recuperables del archivo; todas las reconstrucciones
   usan la revisión vigente verificada y se etiquetan `HISTORICAL_REPLAY`, nunca como
   observaciones originales en vivo (misión §6).
3. **Asia no es sesión del programador:** es una ventana reconstruida (Tokio→Londres,
   00:00–08:00Z, 32 slots M15), consistente con el único reference existente (11-30).
4. **Londres 08:30:** definido en el scheduler canónico (`session_schedule.py`), inventariado
   pero fuera de la matriz de 3 columnas solicitada; no se reprodujo en esta misión.

## 6. Protección de producción ( invariantes verificados )

- `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`. Cero órdenes (también DEMO).
- Sin M5/M1, sin cambios de estrategia, sin despliegue, sin cambios de tareas programadas,
  sin reinicio del servidor.
- Sin reemplazo de originales válidos, sin modificación de `latest.json`.
- Sin push, sin merge a `main`. Todo el contenido quedó conservado en `recovery_ict3_historical/`.
- Health final de Eva (solo lectura): `HEALTHY`, motor `LIVE`, MT5 `CONNECTED`, catálogo 33,
  `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`. Rama local sin cambios: `report/bloqueos-gpt-20261209`.

## 7. Rutas y revisiones

- Aislamiento: `C:\Users\v_jac\Desktop\MT5-POI-Compartido\recovery_ict3_historical\`
  - `MATRIZ_RECUPERACION.md`, `CERTIFICACION.json`, `INVENTARIO_HISTORICO.md`,
    `README_CAPACIDAD_RECUPERACION.md`, `INFORME_FINAL.md`
  - `replay_historical.py`, `certify_recovery.py`, `classify_unrecoverable.py`,
    `run_all.log`, `snapshots/`
- Repositorio: `C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0` @ `report/bloqueos-gpt-20261209`
- Remoto: `https://github.com/vjack666/SMC3.0.git` (`origin/main`). Sin publicación.
- Motor ICT 2.0: `f453bf2a9d35997cec774048a7ead25237399ac9`
- Programador: `session_schedule.py` @ `77e7cf8`
- Contrato de memoria: Engram `smc3.0` (handoff guardado), Graphify actualizado
  (1139 nodos / 2847 aristas / 66 comunidades); `docs/ict3/BITACORA_IA.md` y
  `docs/AI_MEMORY_GRAPH.md` actualizados.

## 8. Capacidad permanente

`replay_historical.py` es reutilizable e idempotente: rangos y sesiones personalizables,
detección de faltantes, resume tras interrupción, `--force` para recomputar, clasificación
de recuperación y certificación. Aislada de producción, no desplegada. Documentada en
`README_CAPACIDAD_RECUPERACION.md` para futuras caídas.
