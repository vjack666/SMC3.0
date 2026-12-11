# M2 Dukascopy Monday-window preflight — 2026-12-11

## Scope and current state

This candidate was prepared on runtime commit `6dd8c7f578047171454886a149c88bf89b539202`. It addresses only how the Dukascopy session reader handles the Sunday-to-Monday boundary for Brent (`UKOUSD`) and WTI (`USOUSD`). The one-file change was promoted to the scheduled runtime at 2026-12-11 17:46 UTC as recorded below. No task or account setting changed, and no live snapshot has been produced.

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

The M2/M3–6 coordination confirmed no concurrent runtime write and no M3–6 promotion of `dukascopy_session.py`. Before the write, all four scheduled session tasks were `Ready`, no session dispatcher/capture/publisher process was active, and the code path was outside the scheduled service windows. The actual scheduler Python executable and runtime cwd were used for a no-MT5/no-publish preflight.

At 2026-12-11 17:46:25 UTC, candidate commit `c029d42b4e85ffeb22d07d58a962d8a627d57f94` was copied to `C:\Users\v_jac\.codex\worktrees\ict3-session-runtime\SMC3.0\tools\london\dukascopy_session.py`.

- Previous runtime file SHA-256: `d0215801d7096af67f89f740f15da983c3b7b25b323fca9da74195f373b313b1`.
- Pre-write backup: `C:\Users\v_jac\.codex\worktrees\ict3-m2-duka-sunday-20261211\rollback\dukascopy_session.py.6dd8c7f.before`, SHA-256 identical to the previous file.
- Promoted runtime file SHA-256: `d9f91facc58797d5db688695f0ccd2d8b7382c03b5f7c6dfc37acdd1f2cf853f`, identical to the tested candidate.
- Post-write verification in the exact scheduled interpreter/cwd: `ict.engine()` loaded five components at ICT2 revision `f453bf2a9d35997cec774048a7ead25237399ac9`; `MetaTrader5.initialize` was guarded and never called. The schedule helper returned Brent Monday 01:00 UTC, WTI Sunday 23:00 UTC, and no Brent Sunday open. `git diff --check` passed.
- Import-path verification in the same interpreter/cwd loaded `session_dispatch.py → run_daily.py → dukascopy_session.py` from the canonical runtime; `run_daily.duka` resolved to the promoted module. MT5 initialization remained guarded and no capture function ran.

If any check regresses, restore only the saved `dukascopy_session.py` backup to the runtime path and verify its SHA-256 returns to `d0215801d7096af67f89f740f15da983c3b7b25b323fca9da74195f373b313b1`; then repeat the no-MT5 preflight. Keep the ICT2 pin provisioning and its rollback separate. No task, account, clock, feed, or GitHub publication workflow was altered. The actual scheduled Dec 13/14 oil feed and final Monday candle still require evidence; the implementation has not earned live-session credit.
