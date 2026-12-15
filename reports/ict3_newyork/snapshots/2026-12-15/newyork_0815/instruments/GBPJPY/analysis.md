# GBPJPY - ICT 3.0 newyork_0815 snapshot

> Built from the real output of `ict.ict_chart` (revision `f453bf2a9d35997cec774048a7ead25237399ac9`). Engine mode: **OBSERVE_ONLY_NO_ORDER**. `entry_authorized` is preserved verbatim.

## 1. Identification

- Instrument: `GBPJPY`; frame: `M15`; time basis: `Reloj MT5`
- `asof`: 1797347700 (MT5 clock) = 2026-12-15T13:15:00Z real UTC
- Last closed bar: 1797347700 (MT5 clock) = 2026-12-15T13:15:00Z real UTC
- Broker clock offset: `7200` s. `asof` and all last-closed epochs below are MT5 encoded-clock values; subtract the offset to obtain real UTC.
- Last close by TF: D1=1797292800 (2026-12-15T00:00:00Z MT5 clock), H4=1797336000 (2026-12-15T12:00:00Z MT5 clock), H1=1797346800 (2026-12-15T15:00:00Z MT5 clock), M15=1797347700 (2026-12-15T15:15:00Z MT5 clock)
- Bias: **BULLISH**; status: **OBSERVABLE_SETUP**; reason: `ok`

## 2. Structure / liquidity / POI / events

| TF | Regime (engine) |
|---|---|
| M15 | BULLISH |
| H4 | BULLISH |
| H1 | BULLISH |
| D1 | BULLISH |

- LTF structure: `{"bars": 120, "bos_dir": 1, "momentum": 1, "trend": "BULLISH"}`
- Retest: `"OBSERVED"`
- Liquidity levels: **16**; POI: **648**; ICT events: **6**.
- Event states: ACCEPTANCE_LOST, EXPANSION_NO_ENTRY, POI_INVALID, RETESTING_POI
- Chart objects: `{"event_markers": 14, "horizontal_lines": 16, "zones": 511}`.
- No per-zone lifecycle flag is invented; the engine does not expose one. No full OHLC bars are stored.

- Source files: `analysis.json`, `poi.json`, `liquidity.json`, `events.json`, `chart_objects.json`.
