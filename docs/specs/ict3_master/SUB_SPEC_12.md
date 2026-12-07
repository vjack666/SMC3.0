# SUB-SPEC 12 — NOTIFICATIONS AND CONTINUOUS TRACKING

## Objective

Notify the user only when meaningful verified developments occur.

## Tasks

- Verify an authorized notification channel.
- Notify once when a new valid case is admitted.
- Notify once on first verified retest.
- Notify once on structural confirmation.
- Notify once on invalidation or expiry.
- Detect and suppress duplicate notifications.
- Preserve notification history.
- Verify notification recovery after restart.
- Include Ecuador timestamps.
- Include supporting candle evidence.
- Include what remains pending.
- Include original event identity.
- Flag shared exposure.
- Link the corresponding Notion report when available.
- Update the existing report after a meaningful state transition with matching event and feed provenance. Do not turn a replayed transition into a live notification or canonical report update.
- Avoid repeated waiting notifications.

## Acceptance criteria

The user receives relevant Spanish notifications without continuous monitoring noise.

Notification delivery must be verified through the actual supported channel.

---

## Audit record

- **Owner:** D
- **Dependencies:** 04,11
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Evidence inspected on 2026-12-02:** The existing local notification and setup-alert suites passed 16 tests, including pending retry after restart, deduplication and stale-input rejection.
- **Remaining acceptance:** The tests exercise controlled transport. A genuine delivery receipt, confirmation of the crash window between delivery and ledger acknowledgment, and a matching Notion lifecycle update are still open.
- **Automated tests:** record executed suites, outcomes and mandatory skips in [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md).
- **Production verification:** record the dated live run and artifact separately from tests and isolated replay.

