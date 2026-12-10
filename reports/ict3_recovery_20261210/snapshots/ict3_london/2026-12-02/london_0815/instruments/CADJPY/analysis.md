# CADJPY - ICT 3.0 historical snapshot (replay)

> Built from the real output of `ict.analyze_cached` (revision `f453bf2a9d35997cec774048a7ead25237399ac9`). Engine mode: **OBSERVE_ONLY_NO_ORDER**. `entry_authorized` is preserved verbatim.

## 1. Identification

- Instrument: `CADJPY`; frame: `M15`; time basis: `Reloj MT5 (replay historico)`

- `asof`: 1796206500 (MT5 clock) = 2026-12-02T08:15:00Z real UTC

- Last closed bar: 1796206500 (MT5 clock) = 2026-12-02T08:15:00Z real UTC

- Broker clock offset: `7200` s. `asof` and all last-closed epochs below are MT5 encoded-clock values; subtract the offset to obtain real UTC.

- Last close by TF: D1=1796169600 (2026-12-02T00:00:00Z MT5 clock), H4=1796198400 (2026-12-02T08:00:00Z MT5 clock), H1=1796205600 (2026-12-02T10:00:00Z MT5 clock), M15=1796206500 (2026-12-02T10:15:00Z MT5 clock)
- Bias: **BULLISH**; status: **WAIT_CONTEXT**; reason: `long_in_premium`

## 2. Structure / liquidity / POI / events

| TF | Regime (engine) |
|---|---|
| D1 | BULLISH |
| H4 | BULLISH |
| H1 | BULLISH |
| M15 | BULLISH |

- LTF structure: `{"bars": 120, "bos_dir": 0, "momentum": -1, "trend": "BULLISH"}`

- Retest: `"OBSERVED"`

- Liquidity levels: **16**; POI: **624**; ICT events: **7**.

- Event states: ACCEPTANCE_LOST, EXPANSION_NO_ENTRY, POI_INVALID, RETESTING_POI

- Chart objects: `{"event_markers": 17, "horizontal_lines": 16, "zones": 491}`.

- No per-zone lifecycle flag is invented; the engine does not expose one. No full OHLC bars are stored.

- Source files: `analysis.json`, `poi.json`, `liquidity.json`, `events.json`, `chart_objects.json`.

