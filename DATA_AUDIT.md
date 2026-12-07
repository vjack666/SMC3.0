# ICT 3.1 Data Audit — Phase 0

## Scope

This audit covers the available local historical evidence in
`C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0-ict3-m15-isolated`.
It did not connect to MT5, read account credentials, or publish data.

## Verified public historical data

The repository contains EUR/USD Dukascopy CSV history under
`datasets/eurusd_dukascopy_20y/`:

- D1: 6,258 candles
- H4: 32,133 candles
- H1: 124,377 candles
- Coverage: 2006-01-01 through 2025-12-31
- Columns: `time,open,high,low,close`
- SHA-256 inventory: `datasets/eurusd_dukascopy_20y/SHA256SUMS`

Primary evidence:

- `datasets/eurusd_dukascopy_20y/README.md`
- `datasets/eurusd_dukascopy_20y/metadata.json`

The reported SHA-256 values have not been reverified in this Phase 0 pass.

## M15 and MT5 coverage

The available EUR/USD Dukascopy archive contains no M15 candles.
The Dukascopy source and broker/spread provenance differ from a broker-specific
MT5 export, so these files must not be substituted for MT5 M15 history.

The repository has M15 analysis snapshots, but they are result/evidence
snapshots rather than a complete, documented historical raw-data archive.
No verified local SQL dump or complete EUR/USD M15 MT5 export was found.

## Dataset integrity status

| Check | Status | Result |
| --- | --- | --- |
| D1/H4/H1 file inventory | IMPLEMENTED | Counts and coverage are documented |
| SHA-256 manifest present | IMPLEMENTED | `SHA256SUMS` exists |
| SHA-256 values reverified | NOT_STARTED | No independent Phase 0 hash pass was run |
| Duplicate/missing candle audit | INSUFFICIENT_EVIDENCE | No real-data deduplication report |
| Broker symbol specification | INSUFFICIENT_EVIDENCE | No complete M15 MT5 symbol manifest |
| Live MT5 M15 archive | BLOCKED | No verified historical M15 MT5 export |

## Existing replay protocol

- `ict3_simulation.py` defines an MT5 historical collection path.
- `ict3_oos.py` and `test_ict3_oos.py` support synthetic OOS inventory tests.
- `docs/ict3/FASE_07_PROTOCOLO_OOS.md` explicitly defines real coverage as
  pending until real candles are supplied.
- Reproducible synthetic command:
  `.\.venv\Scripts\python.exe -m unittest test_ict3_oos -v`

## Gate A status

Gate A — Data integrity and reproducibility: `INSUFFICIENT_EVIDENCE`.

Required before a real-data quantitative claim:

1. Verified broker-specific EUR/USD M15 MT5 export.
2. D1/H4/H1/M15 coverage and first/last candle timestamps.
3. Duplicate, missing, malformed, and incomplete candle reports.
4. Broker symbol, digits, point, tick size, and timezone metadata.
5. Dataset manifest, SHA-256 hashes, and reproducible restore command.
6. Deterministic offline replay using no active MT5 connection.
