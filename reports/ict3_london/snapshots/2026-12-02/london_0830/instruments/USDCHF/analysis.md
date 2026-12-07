# USDCHF - ICT 3.0 London 08:30 snapshot

> Built from the real output of `ict.ict_chart` (revision `f453bf2a9d35997cec774048a7ead25237399ac9`). Engine mode: **OBSERVE_ONLY_NO_ORDER**. `entry_authorized` is preserved verbatim.

## 1. Identification

- Instrument: `USDCHF`; frame: `M15`; time basis: `Reloj MT5`
- `asof`: 1796207400 (MT5 clock) = 2026-12-02T08:30:00Z real UTC
- Last closed bar: 1796207400 (MT5 clock) = 2026-12-02T08:30:00Z real UTC
- Broker clock offset: `7200` s. `asof` and all last-closed epochs below are MT5 encoded-clock values; subtract the offset to obtain real UTC.
- Last close by TF: D1=1796169600 (2026-12-02T00:00:00Z MT5 clock), H4=1796198400 (2026-12-02T08:00:00Z MT5 clock), H1=1796205600 (2026-12-02T10:00:00Z MT5 clock), M15=1796207400 (2026-12-02T10:30:00Z MT5 clock)
- Bias: **BEARISH**; status: **WAIT_CONTEXT**; reason: `h4_against_short`

## 2. Structure / liquidity / POI / events

| TF | Regime (engine) |
|---|---|
| M15 | BULLISH |
| H4 | BULLISH |
| H1 | BULLISH |
| D1 | BEARISH |

- LTF structure: `{"bars": 120, "bos_dir": 1, "momentum": 1, "trend": "BULLISH"}`
- Retest: `"OBSERVED"`
- Liquidity levels: **14**; POI: **645**; ICT events: **5**.
- Event states: ACCEPTANCE_LOST, ACCEPTED_BREAK_WAIT_RETEST, EXPANSION_NO_ENTRY, POI_INVALID
- Chart objects: `{"event_markers": 12, "horizontal_lines": 14, "zones": 510}`.
- Zone lifecycle, when present, is verified against engine candidates. No full OHLC bars are stored.

- Source files: `analysis.json`, `poi.json`, `liquidity.json`, `events.json`, `chart_objects.json`.
