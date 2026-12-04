# R4 independent portability and reproducibility report

**Run:** `20261204T205301Z` (executed 2026-12-04 20:56 UTC)  
**Scope:** PKG-13 / PKG-14 / PKG-16 shared evidence only. No package-specific acceptance mapping was supplied, so these results do not attribute requirement-level approval. Rule correctness was not reviewed or approved.

## Result

**PARTIAL - offline test repetition and extracted-data checks passed on this host; clean-machine portability is not demonstrated.** The exact scope is two independent, minimal working-tree copies on the existing Windows host, using the existing SMC3.0 virtual environment and the local pinned ICT engine checkout. There was no clean secondary machine. The venv was not copied or rebuilt; its `pyvenv.cfg` points to the host's installed Python, and the engine is a local checkout excluded from the main package. No complete dependency lock or wheelhouse was identified. Therefore this is not a fresh-machine bootstrap or clean-host reproducibility claim.

## Reproduction receipts

Both copies contained the test modules, top-level Python project modules, required static UI files, the `motor_smc` tree including `motor_smc/fuentes/ict2`, and the copied dependency inventory. Both ran:

```text
python -m unittest -q test_ict3_causality test_ict3_schema
```

- `runs/20261204T205301Z/receipts/clean_execution_1.json`: PASS, 18 tests, 0.698 s.
- `runs/20261204T205301Z/receipts/clean_execution_2.json`: PASS, 18 tests, 0.565 s.
- Both used pinned engine revision `f453bf2a9d35997cec774048a7ead25237399ac9`; the copied engine checkouts report that revision and a clean engine worktree.
- A non-fatal `Pandas4Warning` appeared in both stderr logs.
- The copies derive from the current modified project working tree, not a clean Git checkout. The root checkout was already dirty; no branch or checkout changes were made.

## CSV and extraction evidence

All 12 EURUSD/GBPUSD CSVs (D1, H4, H1, M15, M5, M1) passed checks recorded in `runs/20261204T205301Z/logs/csv_validation.json`:

- Exact 18-column header and non-empty fields; numeric epoch, OHLC, volumes, spread, and terminal build parse; finite OHLC with values bounded by low/high.
- Per-file symbol/timeframe and row counts agree with `extraction_manifest.json`.
- Epochs are strictly increasing and unique; UTC ISO timestamps match epoch values.
- Focal window `2026-11-25T00:00:00Z` through `2026-12-04T20:50:38Z` is inclusive; all 12 focal counts match the manifest.
- SHA-256 for each CSV is in the validation JSON and `runs/20261204T205301Z/hashes.sha256`.

The extraction report and manifest agree on the 12 series, their counts, dates, source package and focal counts. The manifest records extraction from an already-connected MT5 demo terminal (`MetaQuotes-Demo`) and includes the terminal executable's absolute path and masked account identifier. This R4 run did not execute the extractor or connect to MT5; source authenticity and market-data accuracy were not independently authenticated.

## Portability, paths, network, and operational boundary

- **Personal/host-specific paths: found.** `repro/environment.json`, `repro/engine_build.json`, `repro/RUNBOOK.md`, and extraction metadata contain absolute host-specific paths; the extraction manifest also records an absolute terminal executable. The environment is not relocatable as recorded. CSV rows expose only a masked account identifier, not balances or an unmasked login. Test warning logs include the copied local path.
- **Network isolation: not independently instrumented.** Only the offline unittest command was requested and run; no extractor, installer, web client, or server command was invoked. Network egress was not blocked or packet-captured, so this is not a claim that the host was physically network-isolated.
- **Operational access:** no MT5 initialize/connect call was requested by this run; no trades, account changes, extractor execution, application launch, or server start/stop/restart occurred. The historical extraction metadata's `terminal_connected=true` describes the earlier data collection, not this verification.
- **Clean machine:** unavailable. Exact reproduction scope is the same Windows host, the existing SMC3.0 venv/dependency inventory, two independent minimal copies of its modified working tree, and the copied local engine checkout at the pinned revision.

## Evidence files

- `runs/20261204T205301Z/logs/clean_execution_{1,2}.stdout.txt` and `.stderr.txt`
- `runs/20261204T205301Z/receipts/clean_execution_{1,2}.json`
- `runs/20261204T205301Z/logs/csv_validation.json`
- `runs/20261204T205301Z/hashes.sha256`

This report addresses portability, data serialization, repeatability, path leakage, and execution boundaries only. It does not evaluate SMC rule definitions or approve detector accuracy.