# M2 Dukascopy Monday-window preflight — 2026-12-11

## Scope and current state

This is an isolated candidate based on runtime commit `6dd8c7f578047171454886a149c88bf89b539202`. It addresses only how the Dukascopy session reader handles the Sunday-to-Monday boundary for Brent (`UKOUSD`) and WTI (`USOUSD`). It is not installed in the scheduled runtime, does not change tasks or account settings, and has not produced a live snapshot.

The Friday 2026-12-11 London and New York capture/read jobs remain failed because ICT2 was missing when they ran. They remain excluded from the M2 count (0/10). That blocker is separate from this oil-feed risk.

## Finding

`tools/london/dukascopy_session.py:capture_series()` loads verified archived history, then requests both the previous UTC date and target UTC date for every non-Saturday Dukascopy day. A Monday capture therefore requests Sunday for both oils. `fetch_day()` fails when the provider produces no matching file; a zero-byte M15 file fails CSV schema parsing. The caller makes no symbol-specific Sunday schedule distinction.

Dukascopy's published winter hours list Brent as Monday–Friday 01:00–22:00 GMT and LIGHT/WTI as daily 23:00–22:00 GMT; summer hours are Brent 00:00–21:00 and LIGHT/WTI 22:00–21:00. Source: <https://www.dukascopy.com/swiss/english/cfd/range-of-markets/>.

The local dated archive `datasets/ict3_history_2y_2024-12-11_2026-12-11` is marked `PARTIAL`, so it is diagnostic context only, not live proof. In its 2026-12-06/07 M15 rows, Brent has no Sunday rows; its Monday records are flat at 00:00–00:45 UTC and begin moving at 01:00 UTC. WTI has Sunday rows including the 23:00 UTC reopen, while earlier Sunday rows are flat. These archive chunks contain only timestamp/OHLC fields, so the flat bars cannot prove market activity. Actual 2026-12-13/14 feed bytes must be checked in the scheduled capture.

## Candidate behavior

- Do not request a Sunday Brent file: record that Sunday as `SCHEDULED_CLOSED` from the published hours, explicitly not from missing/empty provider data.
- Continue requesting WTI Sunday data. On the M15 series, require the date-specific scheduled reopen candle (23:00 UTC in winter, 22:00 UTC in summer). A missing or header-only WTI Sunday file fails closed; it is not treated as proof of closure.
- On the M15 series, require Brent's scheduled Monday opening candle (01:00 UTC in winter, 00:00 UTC in summer).
- Preserve the existing requirement for the exact session-cutoff Monday M15 candle and its `finalized` proof. No date, coverage, freshness, provider, or final-candle gate is relaxed.

## Offline verification

`test_dukascopy_session.py`, `test_failure_modes.py`, and `test_session_certification.py`: 45 passed using simulated local files/fetchers only. This covers Brent Sunday exclusion, WTI Sunday header-only rejection, summer/winter UTC opening times, final cutoff-candle finalization, and existing certification/failure behavior. `git diff --check` passed. No MT5 initialization, live feed request, publication, task run, credential access, or order occurred.

This result is a candidate preflight, not credit for any London or New York session. On Monday, the actual scheduled provider capture must prove raw file hashes, the expected oil opening bars, the exact final session candle, complete approved coverage, remote manifest/hash identity, and successful scheduled read before a session can count.

## Promotion and rollback

No runtime write has been made. Promotion requires M2/M3–6 coordination, no active session worker, the normal safe window, a clean pre-promotion backup/hash of `dukascopy_session.py`, and a no-MT5/no-publish preflight in the scheduler environment. If promoted and any check regresses, restore only the file from pre-promotion runtime commit `6dd8c7f578047171454886a149c88bf89b539202`, verify its hash and repeat the no-MT5 preflight. Keep the ICT2 pin provisioning and its rollback separate; do not alter the scheduled tasks, account, clock, feeds, or GitHub publication workflow.
