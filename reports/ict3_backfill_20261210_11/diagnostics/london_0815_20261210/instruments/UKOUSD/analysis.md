# UKOUSD - ICT 3.0 london_0815 snapshot

> Built from the real output of `ict.ict_chart` (revision `f453bf2a9d35997cec774048a7ead25237399ac9`). Engine mode: **OBSERVE_ONLY_NO_ORDER**. `entry_authorized` is preserved verbatim.

## 1. Identification

- Instrument: `UKOUSD`; frame: `M15`; time basis: `UTC (Dukascopy)`
- `asof`: 1796890500 (MT5 clock) = 2026-12-10T08:15:00Z real UTC
- Last closed bar: 1796890500 (MT5 clock) = 2026-12-10T08:15:00Z real UTC
- Broker clock offset: `0` s. `asof` and all last-closed epochs below are MT5 encoded-clock values; subtract the offset to obtain real UTC.
- Last close by TF: D1=1796860800 (2026-12-10T00:00:00Z MT5 clock), H4=1796889600 (2026-12-10T08:00:00Z MT5 clock), H1=1796889600 (2026-12-10T08:00:00Z MT5 clock), M15=1796890500 (2026-12-10T08:15:00Z MT5 clock)
- Bias: **BEARISH**; status: **WAIT_CONTEXT**; reason: `h4_against_short`

## 2. Structure / liquidity / POI / events

| TF | Regime (engine) |
|---|---|
| M15 | BEARISH |
| H4 | BULLISH |
| H1 | BEARISH |
| D1 | BEARISH |

- LTF structure: `{"bars": 120, "bos_dir": 0, "momentum": -1, "trend": "BEARISH"}`
- Retest: `"OBSERVED"`
- Liquidity levels: **17**; POI: **670**; ICT events: **7**.
- Event states: ACCEPTANCE_LOST, EXPANSION_NO_ENTRY, POI_INVALID
- Chart objects: `{"event_markers": 17, "horizontal_lines": 17, "zones": 542}`.
- No per-zone lifecycle flag is invented; the engine does not expose one. No full OHLC bars are stored.

- Source files: `analysis.json`, `poi.json`, `liquidity.json`, `events.json`, `chart_objects.json`.
