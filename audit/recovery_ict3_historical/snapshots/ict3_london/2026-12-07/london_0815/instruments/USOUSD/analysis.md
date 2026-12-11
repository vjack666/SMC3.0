# USOUSD - ICT 3.0 historical snapshot (replay)

> Built from the real output of `ict.analyze_cached` (revision `f453bf2a9d35997cec774048a7ead25237399ac9`). Engine mode: **OBSERVE_ONLY_NO_ORDER**. `entry_authorized` is preserved verbatim.

## 1. Identification

- Instrument: `USOUSD`; frame: `M15`; time basis: `Reloj MT5 (replay historico)`

- `asof`: 1796638500 (MT5 clock) = 2026-12-07T08:15:00Z real UTC

- Last closed bar: 1796638500 (MT5 clock) = 2026-12-07T08:15:00Z real UTC

- Broker clock offset: `7200` s. `asof` and all last-closed epochs below are MT5 encoded-clock values; subtract the offset to obtain real UTC.

- Last close by TF: D1=1796608800 (2026-12-07T02:00:00Z MT5 clock), H4=1796637600 (2026-12-07T10:00:00Z MT5 clock), H1=1796637600 (2026-12-07T10:00:00Z MT5 clock), M15=1796638500 (2026-12-07T10:15:00Z MT5 clock)
- Bias: **BEARISH**; status: **WAIT_CONTEXT**; reason: `h4_against_short`

## 2. Structure / liquidity / POI / events

| TF | Regime (engine) |
|---|---|
| D1 | BEARISH |
| H4 | BULLISH |
| H1 | BULLISH |
| M15 | BEARISH |

- LTF structure: `{"bars": 120, "bos_dir": 0, "momentum": 1, "trend": "BULLISH"}`

- Retest: `"OBSERVED"`

- Liquidity levels: **13**; POI: **619**; ICT events: **8**.

- Event states: ACCEPTANCE_LOST, ACCEPTED_BREAK_WAIT_RETEST, EXPANSION_NO_ENTRY, POI_INVALID

- Chart objects: `{"event_markers": 20, "horizontal_lines": 13, "zones": 514}`.

- No per-zone lifecycle flag is invented; the engine does not expose one. No full OHLC bars are stored.

- Source files: `analysis.json`, `poi.json`, `liquidity.json`, `events.json`, `chart_objects.json`.

