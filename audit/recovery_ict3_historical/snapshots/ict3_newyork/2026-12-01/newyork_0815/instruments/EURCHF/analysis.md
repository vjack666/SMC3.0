# EURCHF - ICT 3.0 historical snapshot (replay)

> Built from the real output of `ict.analyze_cached` (revision `f453bf2a9d35997cec774048a7ead25237399ac9`). Engine mode: **OBSERVE_ONLY_NO_ORDER**. `entry_authorized` is preserved verbatim.

## 1. Identification

- Instrument: `EURCHF`; frame: `M15`; time basis: `Reloj MT5 (replay historico)`

- `asof`: 1796138100 (MT5 clock) = 2026-12-01T13:15:00Z real UTC

- Last closed bar: 1796139000 (MT5 clock) = 2026-12-01T13:30:00Z real UTC

- Broker clock offset: `7200` s. `asof` and all last-closed epochs below are MT5 encoded-clock values; subtract the offset to obtain real UTC.

- Last close by TF: D1=1796169600 (2026-12-02T00:00:00Z MT5 clock), H4=1796140800 (2026-12-01T16:00:00Z MT5 clock), H1=1796140800 (2026-12-01T16:00:00Z MT5 clock), M15=1796139000 (2026-12-01T15:30:00Z MT5 clock)
- Bias: **BULLISH**; status: **WAIT_CONTEXT**; reason: `h4_against_long`

## 2. Structure / liquidity / POI / events

| TF | Regime (engine) |
|---|---|
| D1 | BULLISH |
| H4 | BEARISH |
| H1 | BEARISH |
| M15 | BULLISH |

- LTF structure: `{"bars": 120, "bos_dir": 1, "momentum": 1, "trend": "BULLISH"}`

- Retest: `"OBSERVED"`

- Liquidity levels: **12**; POI: **557**; ICT events: **5**.

- Event states: ACCEPTANCE_LOST, ACCEPTED_BREAK_WAIT_RETEST, EXPANSION_NO_ENTRY, POI_INVALID

- Chart objects: `{"event_markers": 12, "horizontal_lines": 12, "zones": 432}`.

- No per-zone lifecycle flag is invented; the engine does not expose one. No full OHLC bars are stored.

- Source files: `analysis.json`, `poi.json`, `liquidity.json`, `events.json`, `chart_objects.json`.

