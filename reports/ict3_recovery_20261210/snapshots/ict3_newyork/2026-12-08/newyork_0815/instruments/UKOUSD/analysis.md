# UKOUSD - ICT 3.0 historical snapshot (replay)

> Built from the real output of `ict.analyze_cached` (revision `f453bf2a9d35997cec774048a7ead25237399ac9`). Engine mode: **OBSERVE_ONLY_NO_ORDER**. `entry_authorized` is preserved verbatim.

## 1. Identification

- Instrument: `UKOUSD`; frame: `M15`; time basis: `Reloj MT5 (replay historico)`

- `asof`: 1796742900 (MT5 clock) = 2026-12-08T13:15:00Z real UTC

- Last closed bar: 1796742900 (MT5 clock) = 2026-12-08T13:15:00Z real UTC

- Broker clock offset: `7200` s. `asof` and all last-closed epochs below are MT5 encoded-clock values; subtract the offset to obtain real UTC.

- Last close by TF: D1=1796695200 (2026-12-08T02:00:00Z MT5 clock), H4=1796738400 (2026-12-08T14:00:00Z MT5 clock), H1=1796742000 (2026-12-08T15:00:00Z MT5 clock), M15=1796742900 (2026-12-08T15:15:00Z MT5 clock)
- Bias: **BEARISH**; status: **WAIT_CONTEXT**; reason: `h4_against_short`

## 2. Structure / liquidity / POI / events

| TF | Regime (engine) |
|---|---|
| D1 | BEARISH |
| H4 | BULLISH |
| H1 | BEARISH |
| M15 | BEARISH |

- LTF structure: `{"bars": 120, "bos_dir": 0, "momentum": 1, "trend": "BEARISH"}`

- Retest: `"OBSERVED"`

- Liquidity levels: **16**; POI: **679**; ICT events: **9**.

- Event states: ACCEPTANCE_LOST, EXPANSION_NO_ENTRY, POI_INVALID

- Chart objects: `{"event_markers": 22, "horizontal_lines": 16, "zones": 548}`.

- No per-zone lifecycle flag is invented; the engine does not expose one. No full OHLC bars are stored.

- Source files: `analysis.json`, `poi.json`, `liquidity.json`, `events.json`, `chart_objects.json`.

