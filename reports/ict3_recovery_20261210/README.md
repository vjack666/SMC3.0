# ICT 3.0 â€” Historical recovery (2026-12-01 â†’ 2026-12-10)

Staged by the isolated historical backfill for cloud audit. All artifacts are
`HISTORICAL_REPLAY`: the existing ICT 3.0 engine (`f453bf2a9d35997cec774048a7ead25237399ac9`)
replayed against the local 2-year CSV archive with a frozen historical clock.

- 21 validated cutoffs (Asia, London 08:15, New York 08:15) across 2026-12-01..09.
- 3 cutoffs (2026-12-10) are `UNRECOVERABLE` (no source candles in the approved
  archive, which ends 2026-12-09T16:00 MT5 clock = 14:00Z). See INFORME_FINAL.md.
- Production snapshots are untouched: these live under a dedicated folder and
  do NOT overwrite `reports/ict3_london|newyork|asia/snapshots/...` originals.
- Invariants: OBSERVE_ONLY_NO_ORDER, entry_authorized=false, no orders, no M5/M1.

Start with MATRIZ_RECUPERACION.md (final matrix) and INFORME_FINAL.md (full report).
Reusable engine: tools/ict3_recovery/replay_historical.py (isolated, not deployed).
