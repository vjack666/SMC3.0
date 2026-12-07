# Diccionario del contrato `ict3` — Fase 5

Generado desde `ict3_contract.describe()`. Contrato 1.0 · esquema `0.2-research` · modo `OBSERVE_ONLY_NO_ORDER`.

**Autoridad activa:** velas cerradas D1/H4/H1/M15; M15 gobierna ruptura, POI
y retest. El flujo no solicita M5/M1. Las columnas y estados M5/M1 de este
diccionario se conservan únicamente para leer evidencia histórica.

Todos los instantes son epoch Unix en segundos. Los precios están en el
nivel de precisión del símbolo. Ningún campo autoriza una operación.

## Reglas de lectura

1. `authority_timeframes` declara el perfil activo: `D1`, `H4`, `H1`, `M15`.
2. `pending_evidence` explica qué falta en el ciclo M15; `wait_reason` es su unión legible.
3. El bloque `load` mantiene los nombres antiguos para compatibilidad. En la
   salida activa, las cargas M5/M1 son `false`, sus coberturas son cero y
   `load_reason` es `NOT_USED_M15_AUTHORITY`.
4. `entry_authorized` es siempre `false` y `mode` siempre `OBSERVE_ONLY_NO_ORDER`.

## Bloque `ict3` (nivel superior)

| Campo | Tipo | Nulo | Unidad | Procedencia | Significado |
|---|---|---|---|---|---|
| `schema_version` | str | no | - | interno | Version del bloque ict3; hoy 0.2-research. |
| `mode` | str | no | - | interno | Siempre OBSERVE_ONLY_NO_ORDER. |
| `events` | list | no | - | daily_break_studies + link_breaks | Expedientes causales, uno por ruptura aceptada. |
| `load` | dict | no | - | perfil ICT | Metadatos de carga heredados; no se solicitan M5/M1 activamente. |
| `authority_timeframes` | list | no | - | perfil ICT activo | Marcos cerrados requeridos: D1, H4, H1 y M15. Campo aditivo, opcional en payloads anteriores. |

## Evento (`ict3.events[]`)

| Campo | Tipo | Nulo | Unidad | Procedencia | Significado |
|---|---|---|---|---|---|
| `event_id` | str | no | - | daily_break_studies | Identificador determinista de la ruptura. |
| `symbol` | str | no | - | consulta /api/ict | Activo consultado. |
| `session_open` | int | no | epoch s | D1 | Apertura de la sesion diaria. |
| `observed_at` | int | no | epoch s | M15 cerrada | Instante en que se conocio el evento. |
| `state_time` | int | no | epoch s | maquina de estados | Instante del ultimo estado. |
| `accept_time` | int | sí | epoch s | M15 cerrada | Cierre que acepto la ruptura. |
| `level_name` | str | no | - | D1 | PDH o PDL. |
| `level` | int|float | no | precio | D1 | Nivel de liquidez leido. |
| `direction` | int | no | +1/-1 | D1 + M15 | Sentido de la ruptura. |
| `force` | dict | no | - | cuerpo/rango M15 | Medidas de la vela de senal. |
| `link_state` | str | no | - | link_breaks | Resultado de la asociacion causal. |
| `current_state` | str | no | - | maquina de estados | Estado causal actual. |
| `retest_at` | int | sí | epoch s | M15 cerrada | Cierre del retest observado. |
| `poi_candidates` | list | no | - | FVG/OB ICT 2.0 | Zonas canonicas candidatas. |
| `primary_poi` | dict|str | sí | - | link_breaks | Zona principal asociada (objeto) o id heredado de zona. |
| `transition_history` | list | no | - | maquina de estados | Transiciones con hora y motivo. |
| `window_results` | dict | no | - | link_breaks | Resultado por ventana de observacion. |
| `observation_windows` | list | no | - | link_breaks | Ventanas comparables usadas. |
| `pending_evidence` | list | no | - | motor | Evidencia que todavia falta; nunca se inventa. |
| `wait_reason` | str | no | - | motor | Union de pending_evidence o OBSERVATION_ONLY. |
| `entry_authorized` | bool | no | - | politica | Siempre false. |
| `mode` | str | no | - | politica | Siempre OBSERVE_ONLY_NO_ORDER. |
| Campos históricos de confirmación, stop y objetivo | tipos heredados | — | — | `ict3_confirm` | Si aparecen en datos guardados, son evidencia anterior; el payload activo no los produce ni los requiere. |

## Carga heredada (`ict3.load`)

| Campo | Tipo | Nulo | Unidad | Procedencia | Significado |
|---|---|---|---|---|---|
| `m5_loaded` | bool | no | - | compatibilidad | `false` en el flujo activo; no se solicita M5. |
| `m1_loaded` | bool | no | - | compatibilidad | `false` en el flujo activo; no se solicita M1. |
| `last_closed_m5` | int | sí | epoch s | evidencia histórica | `null` en el flujo activo. |
| `last_closed_m1` | int | sí | epoch s | evidencia histórica | `null` en el flujo activo. |
| `coverage` | dict | no | - | compatibilidad | Contadores M5/M1 heredados, todos en cero en el flujo activo. |
| `load_reason` | str | no | - | perfil ICT | `NOT_USED_M15_AUTHORITY` en el flujo activo. |

## Cobertura heredada (`ict3.load.coverage`)

| Campo | Tipo | Nulo | Unidad | Procedencia | Significado |
|---|---|---|---|---|---|
| `m5_bars_closed` | int | no | velas | compatibilidad | Conteo histórico; cero en el flujo activo. |
| `m1_bars_closed` | int | no | velas | compatibilidad | Conteo histórico; cero en el flujo activo. |
| `m5_first_closed` | int | sí | epoch s | evidencia histórica | Cierre M5 más antiguo; null en el flujo activo. |
| `m1_first_closed` | int | sí | epoch s | evidencia histórica | Cierre M1 más antiguo; null en el flujo activo. |
| `events_requested` | int | no | eventos | compatibilidad | Solicitudes históricas; cero en el flujo activo. |

## Transición (`transition_history[]`)

| Campo | Tipo | Nulo | Unidad | Procedencia | Significado |
|---|---|---|---|---|---|
| `from` | str | no | - | maquina de estados | Estado anterior. |
| `to` | str | no | - | maquina de estados | Estado nuevo. |
| `at` | int | no | epoch s | vela cerrada | Instante de la transicion. |
| `reason` | str | no | - | motor | Motivo legible de la transicion. |

## Liquidez conocida (`target_liquidity[]`)

| Campo | Tipo | Nulo | Unidad | Procedencia | Significado |
|---|---|---|---|---|---|
| `kind` | str | no | BROKEN_LEVEL/M5_SWING/M1_SWING | estructura | Tipo de liquidez. |
| `price` | int|float | no | precio | estructura | Precio de la liquidez. |
| `observed_at` | int | no | epoch s | estructura | Instante en que era conocible. |

## Campos heredados conservados en `ict3_breaks`

Se mantienen sin cambio para los consumidores actuales:

`event_id`, `session_open`, `source_open`, `level_name`, `level`, `direction`, `signal_open`, `signal_close`, `body_ratio`, `body_multiple`, `close_extension`, `close_location`, `strong_body`, `strong_range`, `strong_extension`, `strong`, `state`, `observed_at`, `state_time`, `accept_time`, `accept_open`, `failure_time`.

## Claves prohibidas

Nunca aparecen en el bloque: `balance`, `cash_value`, `deal`, `entry`, `equity`, `fill`, `lots`, `margin`, `order`, `pnl`, `position`, `ticket`, `volume`.

## Casos de espera distinguibles

| Clase | Significado | `wait_reason` representativo | `load_reason` |
|---|---|---|---|
| `M15_RETEST_OBSERVED` | Retest M15 observado; no requiere carga inferior. | `OBSERVATION_ONLY` | `NOT_USED_M15_AUTHORITY` |
| `OBSERVATION_ONLY` | Lectura M15 activa sin confirmación de entrada. | `OBSERVATION_ONLY` | `NOT_USED_M15_AUTHORITY` |
| `SIN_RETEST` | Ruptura aceptada todavía sin retest observable. | `RETEST_NOT_OBSERVED` | `NOT_USED_M15_AUTHORITY` (activo) / `NOT_REQUESTED_NO_M15_RETEST` (histórico) |
| `DATOS_AUSENTES` | Caso histórico: no hay velas M5/M1 cerradas utilizables al corte. | `M5_M1_CONFIRMATION_NOT_LOADED` | `LOWER_SOURCE_UNAVAILABLE / LOWER_SOURCE_MALFORMED / NO_CLOSED_M5_BARS_AT_CUTOFF / M1_BARS_UNAVAILABLE_M5_USED` |
| `EVIDENCIA_INSUFICIENTE` | Caso histórico: falta defensa, estructura, stop o liquidez M5/M1. | `M5_M1_CONFIRMATION_NOT_COMPLETE` | `M5_M1_LOADED` |

El clasificador `ict3_contract.classify_wait(block)` devuelve `SIN_RETEST`,
`M15_RETEST_OBSERVED` u `OBSERVATION_ONLY` para el flujo activo; también
reconoce las clases históricas de falta de datos/evidencia y `SIN_ESPERA`.
Está probado en
`test_ict3_contract_dictionary.py`.
