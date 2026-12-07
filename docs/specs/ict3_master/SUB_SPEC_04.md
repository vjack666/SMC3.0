# SUB-SPEC 04 — PERSISTENT SETUP LIFECYCLE MONITOR

## Objective

Maintain continuous causal tracking of admitted events.

## Tasks

- Integrate the existing persistent monitor into the running server.
- Preserve original event identity and causal POI identity.
- Maintain per-event closed-candle checkpoints within the selected account scope. Preserve each feed's own radar and notice ledgers.
- Track subsequent closed M5 candles.
- Recover missed closed candles chronologically.
- Implement durable event history.
- Distinguish waiting, retest, defense and structural confirmation.
- Preserve native engine states separately from monitoring states.
- Handle invalidation and expiry.
- Prevent expired events from entering a new session.
- Pause cases when data is stale or missing.
- Restore monitoring after application restart.
- Prevent duplicate processing and notifications within the same scope, including restart and replay. Never resume a checkpoint against another account's history.
- Track shared currency exposure.
- Verify live operation independently of the dashboard ranking.

## Acceptance criteria

A valid event remains tracked even when it disappears from the dashboard ranking.

A retest, wick or open candle must never be misclassified as structural confirmation.

Confirmation does not authorize an order.

---

## Audit record

- **Owner:** B
- **Dependencies:** 01,02,03
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Existing implementation and verified capabilities:** OPS-01/OPS-05 retain account-scoped state and reject invalid checkpoints. A controlled replay changed the available account settings during recovery and verified that the higher and lower timeframes both use the settings captured at the start of that poll.
- **Missing functionality:** verify monitor restart and deduplication on the intended active account. Recovery still pauses when a checkpoint predates the available M15 history.
- **Automated tests:** record executed suites, outcomes and mandatory skips in [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md).
- **Production verification:** record the dated live run and artifact separately from tests and isolated replay.

