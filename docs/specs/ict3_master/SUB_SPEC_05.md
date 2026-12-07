# SUB-SPEC 05 — COMPLETE MULTI-TIMEFRAME OHLC EVIDENCE

## Objective

Provide sufficient real MT5 candle evidence to reconstruct accurate charts.

This is a critical missing capability for the Notion research library.

## Tasks

- Identify the existing MT5 historical-data interfaces.
- Bind the clock, opening proof and native ICT reads to one privately verified MT5 feed per capture. Report provider, cutoff and clock offset without a login, terminal path or private state key.
- Export OHLC and timestamps for D1, H4, H1, M15, M15 and M15 where supported.
- Support W1 and MN1 when genuinely available.
- Include volume and spread fields only when available and relevant.
- Distinguish closed and open candles.
- Store canonical UTC timestamps.
- Preserve original broker timestamps and clock offset.
- Verify candle ordering and uniqueness.
- Detect missing candles and historical coverage gaps.
- Expose exact candle evidence supporting BOS, CHoCH, MSS and liquidity events.
- Expose candle evidence supporting POI creation, mitigation and invalidation.
- Include sufficient history to display the original POI formation.
- Avoid arbitrary 30-day restrictions.
- Implement targeted historical retrieval for older relevant POIs.
- Design a separate evidence package or storage contract when full OHLC would exceed snapshot size limits.
- Maintain manifest references and SHA-256 integrity checks.

Do not increase the existing compact snapshot limit merely to accommodate full historical OHLC.

Do not publish unnecessary duplicated datasets.

## Acceptance criteria

A consumer must be able to reconstruct real candlestick charts from verified MT5 evidence without inventing prices or missing candles.

---

## Audit record

- **Owner:** C
- **Dependencies:** 01,02
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Existing implementation and verified capabilities:** the compact package includes last-closed coverage by timeframe, native references and opening M15 evidence where available. The canonical daily captures pin one journal configuration for freshness/opening and engine analysis.
- **Missing functionality:** inventory and test against the required tasks above; an undocumented result is not a pass.
- **Automated tests:** record executed suites, outcomes and mandatory skips in [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md).
- **Production verification:** record the dated live run and artifact separately from tests and isolated replay.

