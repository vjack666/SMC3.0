# SUB-SPEC 16 — END-TO-END PRODUCTION CERTIFICATION

## Objective

Demonstrate that the complete system works in genuine production conditions.

## Required chain

MT5\
→ ICT engine\
→ Dynamic discovery\
→ Persistent event monitor\
→ Multi-timeframe evidence\
→ Real chart generation\
→ GitHub publication\
→ GPT interpretation\
→ Macroeconomic thesis\
→ Notion report\
→ Subsequent tracking\
→ Outcome review

## Tasks

- Verify the updated running server revision.
- Verify native MT5 connectivity against the intended private identity and broker server. Record the active dedicated demo and the prior demo as separate evidence sources.
- Verify canonical-to-broker mapping, unresolved and ambiguous symbols, current UTC-normalized quotes, and closed historical coverage by timeframe.
- Verify genuine live monitor cycles.
- Verify a genuine scheduled London snapshot.
- Verify a genuine scheduled New York snapshot.
- Verify remote integrity and freshness.
- Verify independent GPT consumption.
- Verify selected report creation in Notion.
- Verify real chart rendering.
- Verify a genuine state-change notification when a qualifying event occurs.
- Verify report updates after meaningful state changes.
- Verify terminal outcome documentation.
- Verify controlled application restart.
- Verify persistent state recovery and idempotency after restart within the same feed. Include a second demo with colliding symbol, timestamp and ticket values and verify that its checkpoints, notices, journal, evidence and research outcomes remain isolated.
- Verify that no orders were placed or modified.

If no genuine qualifying market event occurs, do not fabricate one.

Use replay for implementation testing and retain live certification as PENDING_SCHEDULED_VALIDATION.

---

## Audit record

- **Owner:** Integración
- **Dependencies:** 01–15
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Existing implementation and verified capabilities:** reconcile against the live system and pinned evidence in [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md).
- **Missing functionality:** inventory and test against the required tasks above; an undocumented result is not a pass.
- **Automated tests:** record executed suites, outcomes and mandatory skips in [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md).
- **Production verification:** record the dated live run and artifact separately from tests and isolated replay.
- **2026-12-02 checkpoint:** The dedicated demo is connected and the existing guard isolates local observation from canonical publication. Certification remains open for coverage, the revised worker after controlled activation, live state recovery, genuine demo snapshots and downstream delivery. Keep `OBSERVE_ONLY_NO_ORDER` and `entry_authorized=false`.

