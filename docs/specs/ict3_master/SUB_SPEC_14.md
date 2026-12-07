# SUB-SPEC 14 — HISTORICAL REPLAY AND VALIDATION

## Objective

Validate the complete analytical pipeline against historical and controlled evidence.

## Tasks

- Audit available historical MT5 data.
- Reuse existing historical databases with a verified feed identity.
- Verify historical data coverage separately for each account, including UTC cutoff, broker symbol, timeframes and gaps. Keep unscoped historical archives out of scoped checkpoint recovery.
- Run causal closed-candle replay.
- Reproduce accepted and rejected breaks.
- Verify causal POI associations.
- Verify original POI continuity.
- Verify retest and confirmation logic.
- Verify invalidation and expiry.
- Verify historical chart reconstruction.
- Verify missed-candle recovery.
- Verify persistent state after restart.
- Verify notification deduplication.
- Verify report generation.
- Verify Notion publishing idempotency using authorized test destinations.
- Verify GitHub publication recovery.
- Run relevant regression suites.
- Resolve blocked tests.
- Separate replay, simulated and live production evidence.

## Acceptance criteria

All mandatory tests pass.

No blocked or skipped mandatory test may be counted as successful.

Any legitimately optional test must have its exclusion documented.

---

## Audit record

- **Owner:** B e integración
- **Dependencies:** 01–13
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Existing implementation and verified capabilities:** VAL-01 regression covers chronological recovery without fabricated bars, stale quotes, a checkpoint older than available M15 history and common settings across timeframes. In a separate native demo read, EURUSD and the three resolved indices each returned 550 ordered, unique closed bars per timeframe across D1, H4, H1, M15, M15 and M15.
- **Missing functionality:** replay the reported EURUSD checkpoint on a copy of its original account state with same-feed D1/H4/H1/M15 coverage. Certify the running recovery path after that evidence exists.
- **Automated tests:** record executed suites, outcomes and mandatory skips in [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md).
- **Production verification:** record the dated live run and artifact separately from tests and isolated replay.

