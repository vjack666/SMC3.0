# CADJPY - ICT 3.0 London 08:30 snapshot

> Built from the real output of `ict.ict_chart` (revision `f453bf2a9d35997cec774048a7ead25237399ac9`). Engine mode: **OBSERVE_ONLY_NO_ORDER**. `entry_authorized` is preserved verbatim.

## 1. Identification

- Instrument: `CADJPY`; frame: `M15`; time basis: `Reloj MT5`
- `asof`: 1796121000 (MT5 clock) = 2026-12-01T08:30:00Z real UTC
- Last closed bar: 1796121000 (MT5 clock) = 2026-12-01T08:30:00Z real UTC
- Broker clock offset: `7200` s. `asof` and all last-closed epochs below are MT5 encoded-clock values; subtract the offset to obtain real UTC.
- Last close by TF: D1=1796083200 (2026-12-01T00:00:00Z MT5 clock), H4=1796112000 (2026-12-01T08:00:00Z MT5 clock), H1=1796119200 (2026-12-01T10:00:00Z MT5 clock), M15=1796121000 (2026-12-01T10:30:00Z MT5 clock)
- Bias: **BULLISH**; status: **WAIT_CONTEXT**; reason: `long_in_premium`

## 2. Structure / liquidity / POI / events

| TF | Regime (engine) |
|---|---|
| M15 | BEARISH |
| H4 | BULLISH |
| H1 | BULLISH |
| D1 | BULLISH |

- LTF structure: `{"bars": 120, "bos_dir": 0, "momentum": -1, "trend": "BEARISH"}`
- Retest: `"OBSERVED"`
- Liquidity levels: **15**; POI: **661**; ICT events: **5**.
- Event states: ACCEPTANCE_LOST, ACCEPTED_BREAK_WAIT_RETEST, POI_INVALID, RETESTING_POI
- Chart objects: `{"event_markers": 12, "horizontal_lines": 15, "zones": 522}`.
- No per-zone lifecycle flag is invented; the engine does not expose one. No full OHLC bars are stored.

- Source files: `analysis.json`, `poi.json`, `liquidity.json`, `events.json`, `chart_objects.json`.
