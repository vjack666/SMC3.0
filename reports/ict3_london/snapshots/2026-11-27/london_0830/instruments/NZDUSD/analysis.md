# NZDUSD - ICT 3.0 London 08:30 snapshot

> Built from the real output of `ict.ict_chart` (revision `f453bf2a9d35997cec774048a7ead25237399ac9`). Engine mode: **OBSERVE_ONLY_NO_ORDER**. `entry_authorized` is preserved verbatim.

## 1. Identification

- Instrument: `NZDUSD`; frame: `M15`; time basis: `Reloj MT5`
- `asof`: 1795775400 (MT5 clock) = 2026-11-27T08:30:00Z real UTC
- Last closed bar: 1795775400 (MT5 clock) = 2026-11-27T08:30:00Z real UTC
- Broker clock offset: `7200` s. `asof` and all last-closed epochs below are MT5 encoded-clock values; subtract the offset to obtain real UTC.
- Last close by TF: D1=1795737600 (2026-11-27T00:00:00Z MT5 clock), H4=1795766400 (2026-11-27T08:00:00Z MT5 clock), H1=1795773600 (2026-11-27T10:00:00Z MT5 clock), M15=1795775400 (2026-11-27T10:30:00Z MT5 clock)
- Bias: **BEARISH**; status: **WAIT_CONTEXT**; reason: `h4_against_short`

## 2. Structure / liquidity / POI / events

| TF | Regime (engine) |
|---|---|
| M15 | BULLISH |
| H4 | BULLISH |
| H1 | BULLISH |
| D1 | BEARISH |

- LTF structure: `{"bars": 120, "bos_dir": 0, "momentum": -1, "trend": "BULLISH"}`
- Retest: `"OBSERVED"`
- Liquidity levels: **20**; POI: **621**; ICT events: **7**.
- Event states: ACCEPTANCE_LOST, ACCEPTED_BREAK_WAIT_RETEST, EXPANSION_NO_ENTRY, POI_INVALID
- Chart objects: `{"event_markers": 16, "horizontal_lines": 20, "zones": 496}`.
- No per-zone lifecycle flag is invented; the engine does not expose one. No full OHLC bars are stored.

- Source files: `analysis.json`, `poi.json`, `liquidity.json`, `events.json`, `chart_objects.json`.
