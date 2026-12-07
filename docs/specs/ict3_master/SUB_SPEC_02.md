# SUB-SPEC 02 — ICT ENGINE INTEGRITY

## Objective

Preserve ICT 3.0 as the single authoritative technical engine.

## Tasks

- Audit the active ICT methodological rules.
- Verify D1 → H4 → H1 → M15 → M15 relationships.
- Verify BOS, CHoCH and MSS detection.
- Verify body-close confirmation requirements.
- Verify displacement detection.
- Verify FVG, IFVG and Order Block detection where supported.
- Verify causal POI association.
- Verify POI origin timeframe and creation timestamp.
- Verify POI lifecycle and structural invalidation.
- Verify premium, discount and equilibrium calculations.
- Verify liquidity sweeps versus accepted breaks.
- Verify daily and historical liquidity references.
- Verify retest and structural confirmation requirements.
- Verify observation geometry without promoting it to entry, stop or target policy.
- Preserve the existing minimum reward-to-risk policy.
- Preserve stochastic M15 as context, not an independent trigger.
- Prevent look-ahead bias.
- Verify broker timestamp normalization separately for each account/feed using its own clock reference. Use the same verified account for D1, H4, H1 and M15 through the single ICT engine.

Do not introduce ATR or alter canonical ICT rules to increase signal frequency.

Do not invent missing engine outputs.

## Acceptance criteria

Every published technical conclusion must be traceable to actual engine evidence and causally available closed candles.

---

## Audit record

- **Owner:** B
- **Dependencies:** —
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Existing implementation and verified capabilities:** the same verified MT5 settings are used for M15 recovery and M15 reads. The scoped candle adapter resolves broker codes inside the verified connection. The native demo monitor probe at 2026-12-02 15:08:22 UTC observed a +7,200-second broker offset. Canonical rules and cutoffs are preserved.
- **Missing functionality:** certify D1 through M15 on each supported symbol and check the broker offset again across sessions, disconnects and seasonal transitions.
- **Automated tests:** record executed suites, outcomes and mandatory skips in [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md).
- **Production verification:** record the dated live run and artifact separately from tests and isolated replay.

