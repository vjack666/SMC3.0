# Watchlist ICT 3.0 (radar de solo lectura)

`watchlist.py` contiene un builder puro: no consulta MT5, no usa reloj de pared,
no hace red y no publica. Recibe observaciones **ya cerradas** en un `cutoff`
causal y devuelve un radar compacto. Lo usan dos productores:

- `tools/london/export_london.py` → `watchlist.json` dentro del snapshot de Londres +15,
  incluido en `files[]` del manifiesto y verificado por SHA-256 LF-normalizado.
- `motor_smc/servicio.py` → radar cacheado, reconstruido solo cuando cambia el
  cierre M15 (`closed_signature`). `GET /api/watchlist` **nunca recalcula**;
  devuelve el último bueno y lo marca `radar_stale=true` si MT5 está caído.

## Contrato

- `schema_version`, `cutoff_utc`, `cutoff_utc_iso`, `broker_clock_offset_seconds`.
- `symbols`: por símbolo, `freshness`, `coverage` (con `last_closed` ya en UTC real),
  `fvg_lifecycle` y banderas `feed_supported`/`auto_watch`.
- `scenarios`: máximo tres, con `id` estable, `current_state`, `prior_state`,
  `reason`, `evidence_refs`, `level_to_watch`, `next_condition`, `invalidation`,
  `expiry_utc`, `mode=OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`.
- `baseline`: si no hay corte comparable anterior, `BASELINE_UNAVAILABLE`.
- `changes`: `NEW`, `STATE_CHANGED` o `NO_LONGER_ACTIVE` desde el corte base.
- `ranking.explanation`: orden determinista; **no es una probabilidad**.
- `empty_reason`: por qué no hay escenarios.
- `gaps`: p. ej. XAUUSD `NOT_IN_AUTO_WATCH` (MT5 lo expone, pero el monitor no lo
  sondea automáticamente; no se añadió ningún horario).

Expiración: un estado sigue vigente durante una sesión (24 h desde `state_time`).
No se revalida una caja por un toque: `lifecycle.historical_revisit.signal=false`.
Si el snapshot antiguo no expone `fvg_context`, se reporta `NOT_EXPOSED`; nunca se
reconstruye lifecycle con evidencia incompleta.

## Corte pre-NY (preparado, NO activo)

`tools/london/prepare_pre_ny_watchlist.py --cutoff <epoch> --rows <json>
[--previous <watchlist.json>] [--broker-offset <s>] --out <draft.json>`
usa el **mismo** builder y escribe el mismo formato. No activa horarios, no
publica, no toca MT5 y no hace commit. Requiere revisión de Rubén antes de
cualquier activación.
