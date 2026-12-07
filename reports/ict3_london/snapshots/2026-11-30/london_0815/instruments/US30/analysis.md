# US30 - ICT 3.0 London 08:15 snapshot

> Built from the real output of `ict.ict_chart` (revision `f453bf2a9d35997cec774048a7ead25237399ac9`). Engine mode: **OBSERVE_ONLY_NO_ORDER**. `entry_authorized` is preserved verbatim.

## 1. Identification

- Instrument: `US30`; frame: `M15`; time basis: `Reloj MT5`
- `asof`: 1796033700 (MT5 clock) = 2026-11-30T08:15:00Z real UTC
- Last closed bar: 1796033700 (MT5 clock) = 2026-11-30T08:15:00Z real UTC
- Broker clock offset: `7200` s. `asof` and all last-closed epochs below are MT5 encoded-clock values; subtract the offset to obtain real UTC.
- Last close by TF: D1=1795824000 (2026-11-28T00:00:00Z MT5 clock), H4=1796025600 (2026-11-30T08:00:00Z MT5 clock), H1=1796032800 (2026-11-30T10:00:00Z MT5 clock), M15=1796033700 (2026-11-30T10:15:00Z MT5 clock)
- Bias: **BEARISH**; status: **WAIT_CONTEXT**; reason: `h4_against_short`

## 2. Structure / liquidity / POI / events

| TF | Regime (engine) |
|---|---|
| M15 | BULLISH |
| H4 | BULLISH |
| H1 | BEARISH |
| D1 | BEARISH |

- LTF structure: `{"bars": 120, "bos_dir": 0, "momentum": 1, "trend": "BULLISH"}`
- Retest: `"OBSERVED"`
- Liquidity levels: **23**; POI: **700**; ICT events: **7**.
- Event states: ACCEPTANCE_LOST, ACCEPTED_BREAK_WAIT_RETEST, EXPANSION_NO_ENTRY, POI_INVALID, RETESTING_POI
- Chart objects: `{"event_markers": 17, "horizontal_lines": 23, "zones": 557}`.
- No per-zone lifecycle flag is invented; the engine does not expose one. No full OHLC bars are stored.

- Source files: `analysis.json`, `poi.json`, `liquidity.json`, `events.json`, `chart_objects.json`.
