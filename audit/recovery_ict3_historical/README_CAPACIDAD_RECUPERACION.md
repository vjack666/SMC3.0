# Capacidad permanente de recuperación histórica ICT 3.0 (aislada)

This directory implements an **isolated, reusable** historical replay capability for
ICT 3.0. It is **not deployed to production** and does not duplicate the analytical
engine: it reuses `ict.analyze_cached` (the existing ICT 3.0 engine, revision
`f453bf2a9d35997cec774048a7ead25237399ac9`) and the existing exporter's document
builders, adapting only the data source (local CSV instead of live MT5) and the clock
(a frozen historical cutoff).

## Files

| File | Purpose |
|---|---|
| `replay_historical.py` | Replay engine + snapshot generation. Supported sessions: London 08:15, New York 08:15, Asia close. CLI: `--run-all`, `--session/--date`, `--symbols`, `--force`. Resumable/idempotent: a valid `manifest.json` is skipped unless `--force`. |
| `certify_recovery.py` | Independent certification: verifies SHA-256 of every file, invariants (`entry_authorized=false`, `OBSERVE_ONLY_NO_ORDER`), cutoff integrity, engine revision, instrument/timeframe coverage, no M5/M1. Writes `MATRIZ_RECUPERACION.md` and `CERTIFICACION.json`. |
| `INVENTARIO_HISTORICO.md` | Historical inventory + discovered session schedule. |
| `run_all.log` | Execution log of the full backfill. |
| `snapshots/` | Staged recovered snapshots (isolated; never published). |

## Reuse for future outages

```powershell
# Recover one session/date
$py = "C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0\.venv\Scripts\python.exe"
cd C:\Users\v_jac\Desktop\MT5-POI-Compartido\recovery_ict3_historical
& $py -u replay_historical.py --session london --date 2026-12-11
& $py -u replay_historical.py --session newyork --date 2026-12-11
& $py -u replay_historical.py --session asia --date 2026-12-11

# Recover a custom range: edit `start`/`end` in main() (--run-all), then run.
# Re-run safely: completed sessions are skipped automatically; --force recomputes.

# Certify everything
& $py certify_recovery.py
```

## Supported capabilities (mission §12)

- Custom date ranges — edit `start`/`end` in `main()`.
- Session selection — `--session`.
- Automatic missing-snapshot detection — `--run-all` + resume check (skips valid manifests).
- Original artifact recovery — originals in production are located and classified, never replaced.
- Historical replay — frozen cutoff, local CSV data, existing engine.
- Partial recovery — unavailable instruments are recorded, not fabricated.
- Resume after interruption — idempotent manifest check.
- Validation & certification — `certify_recovery.py`.

## Hard invariants preserved

- `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`.
- No broker orders (not even DEMO), no M5/M1, no strategy changes.
- No production deployment, no scheduled-task changes, no server restart.
- No replacement of valid original snapshots; no `latest.json` pointer changes.
- No merge into `main`, no push. Output staged only here.
- Data source provenance: MT5 for 31 instruments; Dukascopy only for Brent/WTI.
- No fabricating missing market data; gaps preserved.
- Causal cutoffs: `closed_frame` semantics; terminal bar zeroed; no future candles.

## Known limitations

- Historical engine revisions are not recoverable from the archive; all reconstructions use
  the verified current engine revision `f453bf2…` and are labeled `HISTORICAL_REPLAY`.
- The archive is `PARTIAL` (MT5 index gaps Jul–Sep 2025) but the Dec 2026 window is complete.
- Dukascopy Brent/WTI are UTC; `+7200 s` broker-clock alignment is applied, matching the
  engine's clock domain as verified in existing snapshots.
- Asia `asia_close` is not scheduler-driven; it is reconstructed from the documented
  Tokyo-open→London-open window (00:00Z–08:00Z).
- London `08:30` cutoffs exist in the scheduler but are outside the primary 3-session matrix;
  they are inventoried but not replayed in this mission.
