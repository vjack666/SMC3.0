# Fase 5 — Diccionario de campos del bloque `ict3`

> **Compatibilidad histórica.** Las secciones de confirmación M5/M1 describen
> salidas anteriores y se conservan para interpretar evidencia guardada. El
> flujo activo declara `authority_timeframes=["D1", "H4", "H1", "M15"]`, no
> solicita M5/M1 y devuelve el resultado de `ict.analyze_bars` sin adjuntar
> confirmaciones inferiores.

Contrato de solo lectura del bloque versionado expuesto por `GET /api/ict`.
Describe el esquema activo de `ict.ict3_payload` y los campos M5/M1 históricos
de `ict3_confirm.attach_confirmations`. No define rutas nuevas ni modifica
`smc.py` o `data/`.

- `schema_version`: `0.2-research`
- `mode`: `OBSERVE_ONLY_NO_ORDER` (invariante en bloque y en cada evento)
- `authority_timeframes`: `["D1", "H4", "H1", "M15"]` en la salida activa
- `load`: metadatos históricos; sin cargas M5/M1 activas
- Claves prohibidas en **cualquier** nivel: `entry`, `order`, `fill`, `lots`,
  `volume`, `pnl` (y, por extensión, `position`, `cash_value`, `balance`,
  `equity`, `margin`, `ticket`, `deal`). Ninguna aparece nunca.
- Tiempos: epoch Unix en segundos, derivado de velas **cerradas** con
  `closed <= cutoff`. Ningún instante publicado es posterior al corte.
- Precios: unidades del activo (pips/precio MT5); `número` = `int | float`,
  nunca `bool`.

## 1. Bloque `ict3` (nivel superior)

| Campo | Tipo | Unidad | Nulo | Procedencia | Significado |
|---|---|---|---|---|---|
| `schema_version` | `str` | — | no | `ict3_payload` (interno) | Versión del contrato. Hoy `0.2-research`. |
| `mode` | `str` | — | no | `ict3_payload` | Siempre `OBSERVE_ONLY_NO_ORDER`. |
| `events` | `list[objeto]` | — | no | `daily_break_studies` → `ict3_link.link_breaks` | Uno por ruptura diaria aceptada; puede estar vacío. |
| `authority_timeframes` | `list[str]` | — | opcional en payloads anteriores | perfil ICT activo | `D1`, `H4`, `H1`, `M15`; declara los marcos cerrados activos. |
| `load` | `objeto` | — | no | perfil ICT | Metadatos de compatibilidad; no se solicitan M5/M1. |

## 2. Eventos — campos base

Presentes en **todo** evento activo. La confirmación M5/M1 de §3 solo aparece
en payloads históricos y no se produce en la ruta activa.

| Campo | Tipo | Unidad | Nulo | Procedencia | Significado |
|---|---|---|---|---|---|
| `event_id` | `str` | — | no | `daily_break_studies` / `break_event_id` | Identificador determinista de la ruptura. |
| `symbol` | `str` | — | no | parámetro `symbol` de la consulta | Activo observado (p. ej. `EURUSD`). |
| `session_open` | `int` | epoch s | no | D1 (`day[0]`) | Apertura de la sesión diaria que contiene la ruptura. |
| `observed_at` | `int` | epoch s | no | M15 cerrada (`bar.closed`) | Primer cierre fuera del nivel: cuándo se conoció el evento. |
| `state_time` | `int` | epoch s | no | máquina de estados M15 | Instante del estado actual. |
| `accept_time` | `int` | epoch s | sí | M15 cerrada | Segundo cierre fuera: aceptación de la ruptura. `null` si nunca se aceptó. |
| `level_name` | `str` | — | no | D1 | `PDH` o `PDL`. |
| `level` | `número` | precio | no | D1 (máx./mín. de la sesión anterior) | Nivel de liquidez roto. |
| `direction` | `int` | `+1`/`-1` | no | D1 + M15 | Sentido de la ruptura. |
| `force` | `objeto` | — | no | cuerpo/rango de la vela M15 de señal | Medidas de fuerza (§2.1). |
| `link_state` | `str` | — | no | `ict3_link.associate_pois` | `accepted_with_poi` o `accepted_without_poi`. No cambia `current_state`. |
| `current_state` | `str` | — | no | máquina de estados M15 | `ACCEPTED_BREAK_WAIT_RETEST`, `RETESTING_POI`, `ACCEPTANCE_LOST`, `POI_INVALID` o `EXPANSION_NO_ENTRY`; `OBSERVABLE_SETUP` es histórico. |
| `retest_at` | `int` | epoch s | sí | M15 cerrada | Cierre de la primera vela que toca la POI primaria tras su confirmación. `null` si no hubo retest. |
| `poi_candidates` | `list[objeto]` | — | no | `ict3_link.associate_pois` (FVG/OB ICT 2.0) | Zonas canónicas con auditoría de asociación (§2.2). |
| `primary_poi` | `str` \| `objeto` \| `null` | — | sí | `ict3_link` (`zone_id`) | POI elegible fijado al primer cierre conocido; las demás zonas siguen como secundarias y no sustituyen la primaria. |
| `transition_history` | `list[objeto]` | — | no | `ict3_link.advance_state` | Transiciones ordenadas (§4). |
| `window_results` | `objeto` | — | no | `ict3_link.advance_state` | Resultado comparable por ventana (§2.3). |
| `observation_windows` | `list[int]` | velas M15 | no | `ict3_link` | Ventanas usadas, por defecto `[4, 8, 16, 32]`. No son normativas. |
| `pending_evidence` | `list[str]` | — | no | `ict3_payload` | Evidencia M15 que falta; nunca se inventa. Ver §6. |
| `wait_reason` | `str` | — | no | motor | Unión de `pending_evidence` con `; `, o `OBSERVATION_ONLY` si no falta nada. |
| `entry_authorized` | `bool` | — | no | política | **Siempre `False`.** No autoriza entrada ni orden. |
| `mode` | `str` | — | no | política | **Siempre `OBSERVE_ONLY_NO_ORDER`.** |

### 2.1 `force` — medidas de la vela de señal

| Campo | Tipo | Unidad | Nulo | Procedencia | Significado |
|---|---|---|---|---|---|
| `body_ratio` | `número` | ratio `0..1` | no | cuerpo/rango M15 | `abs(close-open)/rango`. |
| `body_multiple` | `número` | × rango medio | sí | cuerpo / rango medio de 14 velas | `null` si no hay rango medio. |
| `close_extension` | `número` | × rango medio | sí | cierre respecto al nivel | `null` si no hay rango medio. |
| `close_location` | `número` | ratio `0..1` | no | posición del cierre en la vela | Dónde cerró la vela dentro de su rango. |
| `strong` | `bool` | — | no | umbrales `0.70 / 1.5 / 0.50` | `true` si cuerpo, rango y extensión superan umbral. |

### 2.2 Elemento de `poi_candidates`

| Campo | Tipo | Unidad | Nulo | Procedencia | Significado |
|---|---|---|---|---|---|
| `zone_id` | `str` | — | no | objeto FVG/OB (`id`) | Identificador de la zona canónica. |
| `kind` | `str` | — | no | `type.value` | `FVG` u `OB`. |
| `direction` | `int` | `+1`/`-1` | no | objeto FVG/OB | Debe coincidir con la ruptura. |
| `low` | `número` | precio | no | `zone_low` | Límite inferior de la zona. |
| `high` | `número` | precio | no | `zone_high` | Límite superior de la zona. |
| `confirmed_at` | `int` | epoch s | sí | `confirmation_time` | Cuándo era conocible; `null` si no disponible. |
| `first_touch_at` | `int` | epoch s | sí | recomputado sobre velas cerradas | Primer toque tras la confirmación. |
| `association_reason` | `str` | — | sí | `CAUSAL_IMPULSE_RULE` | Por qué es candidata válida; `null` si se rechazó. |
| `rejected_reason` | `str` | — | sí | `ict3_link` | `not_m15_zone`, `confirmed_after_cutoff`, `opposite_direction`, `impulse_bar_unavailable`, `impulse_before_break_sequence`, etc. |

### 2.3 Elemento de `window_results`

Claves: `"4"`, `"8"`, `"16"`, `"32"` (ventanas M15 posteriores a la aceptación).

| Campo | Tipo | Unidad | Nulo | Procedencia | Significado |
|---|---|---|---|---|---|
| `window_bars` | `int` | velas | no | ancho de ventana | Número de velas comparadas. |
| `state` | `str` | — | no | transiciones `at <= horizon` | Estado observable dentro de esa ventana. |
| `retest_within` | `bool` | — | no | transiciones | Si hubo transición a `RETESTING_POI` dentro del horizonte. |
| `bars_observed` | `int` | velas | no | marco cerrado | Velas realmente disponibles. |
| `window_complete` | `bool` | — | no | marco cerrado | Si la ventana está completa al corte. |
| `horizon` | `int` | epoch s | sí | cierre de la última vela de la ventana | `null` si la ventana no está completa. |

## 3. Eventos — subbloque histórico de confirmación M5/M1

Este bloque aparece **solo en payloads históricos** procesados por
`attach_confirmations`; el flujo activo no lo adjunta. Ningún campo crea
entrada, stop operativo, objetivo monetario ni lotaje.

| Campo | Tipo | Unidad | Nulo | Procedencia | Significado |
|---|---|---|---|---|---|
| `confirmation_state` | `str` | — | no | M5/M1 | `WAIT_M5_M1_CONFIRMATION` o `M5_STRUCTURE_CONFIRMED`. |
| `defense_at` | `int` | epoch s | sí | M5 cerrada | Cierre de la primera vela que defiende la POI/nivel tras el retest. |
| `m5_structure_kind` | `str` | `BOS`/`CHOCH`/`MSS` | sí | M5 cerrada (regla C3) | Estructura confirmada **por cierre**, no por mecha. |
| `m5_structure_at` | `int` | epoch s | sí | M5 cerrada | Cierre de la vela de ruptura M5. |
| `m1_structure_kind` | `str` | `BOS`/`CHOCH`/`MSS` | sí | M1 cerrada | Corroboración opcional; nunca sustituye a M5. |
| `m1_structure_at` | `int` | epoch s | sí | M1 cerrada | Cierre de la vela de ruptura M1. |
| `stop_basis` | `str` | — | no | swing causal (regla C5) | `ORIGIN_SWING_INTACT` > `M5_REACTION_EXTREME` > `M1_CONFIRMED_EXTREME` > `NO_STRUCTURAL_STOP`. |
| `stop_price` | `número` | precio | sí | swing causal | Precio **informativo**; no es una entrada y no implica orden. |
| `stop_observed_at` | `int` | epoch s | sí | swing causal | Instante en que el pivote ya era conocible (sin look-ahead). |
| `target_policy_status` | `str` | — | no | liquidez conocida al corte | `NO_STRUCTURAL_REFERENCE`, `NO_STOP_NO_RISK_UNIT`, `NO_KNOWN_LIQUIDITY_AT_CUTOFF`, `TP1_BELOW_3R`, `TP2_BELOW_5R`, `SATISFIED_TP1_3R_TP2_5R`. Observacional, nunca promesa. |
| `target_price` | `número` | precio | sí | liquidez conocida | Nivel de liquidez conocido más cercano. |
| `target_liquidity` | `list[objeto]` | — | no | M5/M1 cerradas | Niveles `{kind, price, observed_at}` (§3.1). |
| `reason` | `str` | — | no | `attach_confirmations._finish` | Motivo explícito del estado de confirmación; se añade solo a eventos procesados. |

### 3.1 Elemento de `target_liquidity`

| Campo | Tipo | Unidad | Nulo | Procedencia | Significado |
|---|---|---|---|---|---|
| `kind` | `str` | — | no | estructura | `BROKEN_LEVEL`, `M5_SWING` o `M1_SWING`. |
| `price` | `número` | precio | no | estructura | Precio de la liquidez conocida. |
| `observed_at` | `int` | epoch s | no | estructura | Instante en que era conocible (`<= cutoff`). |

## 4. `transition_history` — elemento

| Campo | Tipo | Unidad | Nulo | Procedencia | Significado |
|---|---|---|---|---|---|
| `from` | `str` | — | no | máquina de estados | Estado anterior. |
| `to` | `str` | — | no | máquina de estados | Estado nuevo. |
| `at` | `int` | epoch s | no | vela M15 cerrada (`<= cutoff`) | Instante de la transición. |
| `reason` | `str` | — | no | motor | `first_touch_after_confirmation`, `m15_close_back_inside_level_before_retest`, `close_through_structural_boundary_against_direction` o `no_retest_within_max_observation_window_comparable_results`; la razón M5/M1 es histórica. |

Transiciones activas: `ACCEPTED_BREAK_WAIT_RETEST` → `RETESTING_POI` /
`ACCEPTANCE_LOST` / `POI_INVALID` / `EXPANSION_NO_ENTRY`; `RETESTING_POI` →
`POI_INVALID`. `EXPANSION_NO_ENTRY`, `ACCEPTANCE_LOST` y `POI_INVALID` son
terminales. La transición a `OBSERVABLE_SETUP` pertenece a la implementación
histórica.

## 5. `load` — metadatos de compatibilidad histórica

| Campo | Tipo | Unidad | Nulo | Procedencia | Significado |
|---|---|---|---|---|---|
| `m5_loaded` | `bool` | — | no | compatibilidad | `false` en el flujo activo; no se solicita M5. |
| `m1_loaded` | `bool` | — | no | compatibilidad | `false` en el flujo activo; no se solicita M1. |
| `last_closed_m5` | `int` | epoch s | sí | evidencia histórica | `null` en el flujo activo. |
| `last_closed_m1` | `int` | epoch s | sí | evidencia histórica | `null` en el flujo activo. |
| `coverage` | `objeto` | — | no | compatibilidad | Contadores M5/M1 heredados, todos en cero en el flujo activo. |
| `load_reason` | `str` | — | no | perfil ICT | `NOT_USED_M15_AUTHORITY` en el flujo activo; los demás valores son históricos. |

### 5.1 `load.coverage` histórica

| Campo | Tipo | Unidad | Nulo | Procedencia | Significado |
|---|---|---|---|---|---|
| `m5_bars_closed` | `int` | velas | no | compatibilidad | Conteo histórico; cero en el flujo activo. |
| `m1_bars_closed` | `int` | velas | no | compatibilidad | Conteo histórico; cero en el flujo activo. |
| `m5_first_closed` | `int` | epoch s | sí | evidencia histórica | Cierre M5 más antiguo; `null` en el flujo activo. |
| `m1_first_closed` | `int` | epoch s | sí | evidencia histórica | Cierre M1 más antiguo; `null` en el flujo activo. |
| `events_requested` | `int` | eventos | no | compatibilidad | Solicitudes históricas; cero en el flujo activo. |

## 6. Casos activos e históricos

El consumidor distingue los estados activos con `current_state`,
`pending_evidence` y `load.load_reason`. Los casos M5/M1 de datos ausentes e
insuficientes solo describen payloads históricos. En todas las salidas,
`entry_authorized` es `False`.

| Caso | Señales | `load_reason` | Qué falta (nunca se fabrica) |
|---|---|---|---|
| **Sin retest** | `current_state = ACCEPTED_BREAK_WAIT_RETEST`; `retest_at = null`; `pending_evidence` contiene `RETEST_NOT_OBSERVED` o `CAUSAL_POI_NOT_CONFIRMED` | `NOT_USED_M15_AUTHORITY` | La evidencia requerida permanece en M15; no se solicitan marcos inferiores. |
| **Retest M15 observado** | `current_state = RETESTING_POI`; `retest_at` es un cierre M15; `wait_reason = OBSERVATION_ONLY` | `NOT_USED_M15_AUTHORITY` | El contacto queda registrado como observación; no implica confirmación, stop, objetivo ni entrada. |
| **Observación sin evento activo** | Sin `RETEST_NOT_OBSERVED` ni `current_state = RETESTING_POI` | `NOT_USED_M15_AUTHORITY` | La lectura conserva `entry_authorized = False` y no presenta un setup. |
| **Datos M5/M1 ausentes (histórico)** | `pending_evidence` contiene `M5_M1_CONFIRMATION_NOT_LOADED` | `LOWER_SOURCE_UNAVAILABLE`, `LOWER_SOURCE_MALFORMED` u otros motivos heredados | Solo aplica a payloads guardados de la implementación anterior. |
| **Evidencia M5/M1 insuficiente (histórico)** | `pending_evidence` contiene `M5_M1_CONFIRMATION_NOT_COMPLETE` | `M5_M1_LOADED` | Solo aplica a payloads guardados de la implementación anterior. |

Otros estados M15 legítimos: `EXPANSION_NO_ENTRY` (`NO_RETEST_WITHIN_COMPARABLE_WINDOWS`),
`ACCEPTANCE_LOST` y `POI_INVALID`. `OBSERVABLE_SETUP` es un estado histórico y
no lo produce el flujo activo.

## 7. Qué se conserva en `ict3_breaks`

`analyze_cached` mantiene `result["ict3_breaks"]` **sin cambios** para los
consumidores anteriores: es la lista plana de estudios de ruptura diaria
(`daily_break_studies`), anterior al bloque versionado, y
`attach_confirmations` no la toca. Campos conservados:

`event_id`, `session_open`, `source_open`, `level_name`, `level`, `direction`,
`signal_open`, `signal_close`, `body_ratio`, `body_multiple`,
`close_extension`, `close_location`, `strong_body`, `strong_range`,
`strong_extension`, `strong`, `state`, `observed_at`, `state_time`,
`accept_time`, `accept_open`, `failure_time`.

No gana campos de `ict3`, ni campos de orden/entrada. `ict3` y `ict3_breaks`
conviven en el mismo resultado: un cliente antiguo sigue leyendo el formato
previo y un cliente nuevo usa `ict3` para distinguir espera de ausencia de
datos.

## 8. Verificación

```bash
.venv/Scripts/python.exe -m unittest test_ict3_schema -v
```

La suite construye payloads reales con `analyze_cached` +
`attach_confirmations` (ruptura diaria, retest causal, con y sin M5/M1) y
comprueba campos obligatorios, tipos, invariante `entry_authorized=False`,
ausencia de claves de trading en todos los niveles, conservación de
`ict3_breaks` y que ningún instante supera el corte.
