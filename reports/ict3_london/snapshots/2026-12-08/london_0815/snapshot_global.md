# ICT 3.0 London 08:15 snapshot

- snapshot_id: `london0815_20261208_1796717700_35329b5c77`
- London date: `2026-12-08`
- cutoff (UTC): `1796717700` (2026-12-08T08:15:00Z)
- cutoff (Europe/London): `2026-12-08T08:15:00+00:00`
- cutoff (America/Guayaquil): `2026-12-08T03:15:00-05:00`
- broker clock offset: `7200` s; engine cutoff: `1796724900` (2026-12-08T10:15:00Z in MT5 encoded clock)
- generated_at (UTC): `1796717700` (2026-12-08T08:15:00Z)
- engine revision: `f453bf2a9d35997cec774048a7ead25237399ac9`; mode: `[]`
- schema: `ict3-london-snapshot/1.0`; engine schema: `[]`
- symbols: requested=33, exported=0, stale=0, unavailable=33
- validation: **FAIL**
- hashes: SHA-256 over LF-normalized bytes; 3 files, 134862 bytes (see `manifest.json`).

Read `manifest.json` for `coverage_by_symbol_tf` and `freshness_by_symbol_tf`; per-symbol detail is under `instruments/<SYM>/`. `entry_authorized` and `mode` are engine values copied verbatim. No lifecycle flags are invented.

## Where to start

1. Open [validation](validation.json) and check the session date above.
2. Read the instrument summaries; open detailed JSON only as needed.
3. Use [data quality](data_quality.json) and [manifest](manifest.json) for provenance.
