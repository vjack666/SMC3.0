# C04 — Causal charts and shared observation source (P1)
**Maps to:** ICT-06/07/09/10. **Depends on:** C02 and C03 capture schema; focused software tests may run in parallel. Owner: M3/ICT-06/07 implementer; independent reviewer.
**Objective:** make the chart, engine, radar and export agree on exactly what was observable at the same cutoff. Do not add trading signals.

- Use exactly D1/H4/H1/M15 closed bars from the single validated capture (identity, provider, symbol, cutoff, revision and content hash). No independent fetch per chart and no fallback to M5/M1. Chart objects alone are not an OHLC series.
- Trace timestamps separately: origin, confirmation/availability, observation, invalidation, and cutoff. Render an event/POI only when causally available; never backdate discovery or retrospectively modify an earlier snapshot using later invalidation. Keep original causal FVG/POI identity immutable; link any legitimate new entity explicitly.
- Match BOS/CHOCH, PDH/PDL, liquidity, zones and retest against native engine events and the exact closed OHLC series. Higher-timeframe zones must respect their timeframe and availability when projected onto lower charts. Do not use nonvisible/future objects in axes or price scaling.
- Make the radar, watchlist, UI four charts, API, snapshot and PNG sidecars consume one capture identity and expose the same state. Dynamic discovery; zero candidates is valid. No hidden stale-source fallback. Unknown/unsupported timeframes rejected before any provider read.
- Test determinism, append-future-bars invariance for an old cutoff, invalidation-after-cutoff, POI availability, event-time labels, zone bounds and axis scaling, source mismatch, all four timeframes and M1/M5 rejection, zero candidates and missing series. Verify numeric coordinates against JSON/OHLC and inspect four rendered charts for a real, authorized sample when available.
- Preserve safety: OBSERVE_ONLY_NO_ORDER, entry_authorized=false. An observed retest is not an entry; do not add stops, targets or orders.

**Acceptance:** focused positive/negative tests and full candidate regression pass; same capture ID, revision and cutoff for all consumers; historical rendering cannot know future events; four real charts per fully supported instrument, explicit PARTIAL for missing data. Synthetic fixtures certify software only, not live coverage.
**Deliver:** source/consumer mapping, cutoff and causal test matrix, JSON/PNG hash evidence, visual review receipt, unresolved coverage and independent review.
