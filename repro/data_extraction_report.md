# MT5 data extraction report

- Extraction time (UTC): `2026-12-04T20:50:38Z`
- Source: MetaTrader 5 Python package `5.0.6231` attached to the already-running terminal; no alternate provider used.
- Terminal: `MetaTrader 5`, build `6368` (version `500.6368 (2 Dec 2026)`), `C:\Program Files\MetaTrader 5\terminal64.exe`.
- Connected account: `50******08`; mode: **demo**; server: `MetaQuotes-Demo`.
- Requested symbols/timeframes: EURUSD and GBPUSD; D1, H4, H1, M15, M5, M1.
- Requested history: `2024-12-01T00:00:00Z` through extraction time; focal period from `2026-11-25T00:00:00Z` through extraction time.
- `time_epoch_utc` is Unix epoch seconds (UTC). `spread` is the integer reported per MT5 bar (points); volumes are passed through as MT5 values.
- No account change, order/operation, terminal close/restart, explicit terminal synchronization, or third-party data source was used. The script refuses to attach unless the expected terminal process is already running.
- Account identifiers are masked; personal account fields and balances are not exported.

## Exported series

| Symbol | TF | Rows | Earliest UTC | Latest UTC | Bars since 2026-11-25 UTC | File | Result |
|---|---:|---:|---|---|---:|---|---|
| EURUSD | D1 | 522 | 2024-12-02T00:00:00Z | 2026-12-04T00:00:00Z | 8 | `data/EURUSD_D1_20241201_20261204_UTC.csv` | OK |
| EURUSD | H4 | 3125 | 2024-12-02T00:00:00Z | 2026-12-04T20:00:00Z | 48 | `data/EURUSD_H4_20241201_20261204_UTC.csv` | OK |
| EURUSD | H1 | 12475 | 2024-12-02T00:00:00Z | 2026-12-04T20:00:00Z | 189 | `data/EURUSD_H1_20241201_20261204_UTC.csv` | OK |
| EURUSD | M15 | 49863 | 2024-12-02T00:00:00Z | 2026-12-04T20:45:00Z | 756 | `data/EURUSD_M15_20241201_20261204_UTC.csv` | OK |
| EURUSD | M5 | 149521 | 2024-12-02T00:00:00Z | 2026-12-04T20:50:00Z | 2267 | `data/EURUSD_M5_20241201_20261204_UTC.csv` | OK |
| EURUSD | M1 | 747076 | 2024-12-02T00:01:00Z | 2026-12-04T20:50:00Z | 11324 | `data/EURUSD_M1_20241201_20261204_UTC.csv` | OK |
| GBPUSD | D1 | 522 | 2024-12-02T00:00:00Z | 2026-12-04T00:00:00Z | 8 | `data/GBPUSD_D1_20241201_20261204_UTC.csv` | OK |
| GBPUSD | H4 | 3125 | 2024-12-02T00:00:00Z | 2026-12-04T20:00:00Z | 48 | `data/GBPUSD_H4_20241201_20261204_UTC.csv` | OK |
| GBPUSD | H1 | 12473 | 2024-12-02T00:00:00Z | 2026-12-04T20:00:00Z | 189 | `data/GBPUSD_H1_20241201_20261204_UTC.csv` | OK |
| GBPUSD | M15 | 49860 | 2024-12-02T00:00:00Z | 2026-12-04T20:45:00Z | 756 | `data/GBPUSD_M15_20241201_20261204_UTC.csv` | OK |
| GBPUSD | M5 | 149534 | 2024-12-02T00:00:00Z | 2026-12-04T20:50:00Z | 2267 | `data/GBPUSD_M5_20241201_20261204_UTC.csv` | OK |
| GBPUSD | M1 | 747090 | 2024-12-02T00:01:00Z | 2026-12-04T20:50:00Z | 11318 | `data/GBPUSD_M1_20241201_20261204_UTC.csv` | OK |

## Limits and notes

These are the bars returned by the connected terminal for the requested interval, bounded by its reported Max bars setting. Empty or shorter series indicate that the terminal did not return that requested history; no substitute source was used. MT5 history is broker/terminal-provided and not independently authenticated.

Re-run from the project venv while this same terminal is already running: `SMC3.0\.venv\Scripts\python.exe auditorias\run_reproducible\data\extract_mt5_data.py`.
