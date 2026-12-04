# Reproduction runbook

## Environment

- Windows x86-64
- Python 3.12.14
- Existing project virtual environment or dependencies from `repro/requirements.lock.txt`
- MetaTrader5 package 5.0.6231

The offline replay does not initialize MetaTrader5, open a terminal, connect to an account, start the server or emit an order.

## Offline replay

```powershell
.\.venv\Scripts\python.exe repro\replay_csv.py --data repro\data --symbol EURUSD --cutoff 2026-12-04T20:45:00Z --output repro\runs\eurusd_20261204T204500Z.json
```

The CSVs are read as frozen input. The script uses the packaged ICT implementation and sets `analyze_cached` with a replay cutoff. Before importing engine modules, `ict.py` validates the exact `REVISION` marker and pinned SHA-256 manifest. M1 files are split into `*_partNN.csv` chunks and reconstructed in epoch order.

Manifest file sizes and SHA-256 values use LF-normalized bytes for text files. The saved output under `repro/baseline_replay_copy/` is `NOT_ORIGINAL_REFERENCE`; it is not evidence of server equivalence.

## Repeat

Run the command twice into separate output directories and compare JSON decisions after normalizing processing timestamps if present.

## Not demonstrated

- A clean machine or clean virtual environment bootstrap.
- Network isolation.
- Live MT5 integration.
- Independent detector correctness.
