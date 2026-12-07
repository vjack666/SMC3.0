# SUB-SPEC 06 — AUTOMATIC TECHNICAL CHART GENERATION

## Objective

Generate professional multi-timeframe charts for every selected instrument.

## Required charts

- D1: major structure and historical POIs.
- H4: directional context and relevant supply/demand zones.
- H1: intermediate structure and liquidity.
- M15: accepted break and causal POI.
- M15: retest, defense and structural confirmation.
- M15: additional confirmation when supported.
- W1/MN1: optional context when relevant and available.

## Tasks

- Render real OHLC candlestick charts.
- Draw verified POI boundaries.
- Label POI origin timeframe and formation date.
- Mark mitigation and invalidation when verified.
- Draw PDH and PDL.
- Draw current daily highs and lows.
- Draw weekly/monthly liquidity when supported.
- Mark session openings and ranges when available.
- Mark BOS, CHoCH, MSS and displacement.
- Identify the accepted-break candle.
- Identify the first verified retest candle.
- Identify confirmation candles.
- Mark published invalidation levels.
- Mark verified liquidity targets.
- Distinguish actual market observations from projected scenarios.
- Include readable legends and timestamps in Ecuador.
- Preserve source evidence references.
- Generate optimized images or supported interactive chart artifacts.
- Verify rendering quality and consistency.
- Make charts available to Notion publishing.

## Visual requirements

Use a consistent professional design.

Do not use schematic candles when real OHLC is unavailable.

If an exact chart cannot be reconstructed, publish a clearly labeled level map and document the missing data.

## Acceptance criteria

The user must be able to understand each timeframe without opening MT5 or TradingView.

Every plotted candle and technical level must correspond to real source evidence.

---

## Audit record

- **Owner:** C
- **Dependencies:** 05
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Existing implementation and verified capabilities:** the current compact chart objects reference technical levels and native events. Use the pinned evidence index to distinguish level maps from charts backed by complete OHLC.
- **Missing functionality:** inventory and test against the required tasks above; an undocumented result is not a pass.
- **Automated tests:** record executed suites, outcomes and mandatory skips in [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md).
- **Production verification:** record the dated live run and artifact separately from tests and isolated replay.

