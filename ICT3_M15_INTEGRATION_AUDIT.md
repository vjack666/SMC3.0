# ICT 3.0 M15-only integration audit

- Branch/worktree: `fix/ict3-m15-only-integration-20261206` at `..\SMC3.0-ict3-m15-isolated`
- Original branch/worktree: `ict3-ny-read-test-20261127` at `..\SMC3.0`
- Selected ICT2 revision: `f453bf2a9d35997cec774048a7ead25237399ac9`
- Selected source branch: `origin/fix/ict3-m15-causal-lifecycle-20261204` at `1067101b4a870a965572a2dde0c2b0555ed66af5`
- Policy: active ICT requests only `D1, H4, H1, M15`; closed-candle confirmation; causal POI identity retained; `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`.

Changed files in the isolated worktree:

- `app.js`
- `diario.py`
- `ict.py`
- `ict3_link.py`
- `requirements.lock.txt`
- `test_ict3_m15_lifecycle.py`
- `test_ict3_contract_dictionary.py`
- `test_ict3_http_integration.py`
- `test_ict3_ondemand.py`
- `test_ict3_ui_contract.py`
- `tools/rebuild_ict3_m15_isolated.ps1`
- `ICT3_M15_INTEGRATION_AUDIT.md`

Reproducible rebuild:

- Command: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\rebuild_ict3_m15_isolated.ps1`
- This rebuild pins ICT2 revision `f453bf2a9d35997cec774048a7ead25237399ac9`, recreates `.venv`, installs `requirements.lock.txt`, recreates the isolated engine package and identity manifest, and creates separate test runtime directories.
- Exact locked packages: `colorama==0.4.6`, `iniconfig==2.3.1`, `metatrader5==5.0.6231`, `numpy==2.5.5`, `packaging==26.4`, `pandas==3.1.1`, `pluggy==1.7.0`, `pytest==8.3.5`, `python-dateutil==4.0.0`, `tzdata==2026.6`.
- It does not use a deleted temporary runtime or undocumented `PYTHONPATH`.

Final validation:

- ICT suite command: `& .\.venv\Scripts\python.exe -c "import glob, pytest; raise SystemExit(pytest.main(['-q','--tb=short',*sorted(glob.glob('test_ict3_*.py'))]))"`
- Result: `137 passed, 1 warning` (upstream vendored Pandas4Warning).
- `node --check app.js`: passed.
- `git diff --check`: passed.

Isolated server and live MT5:

- Listener: `127.0.0.1:8791`, not `127.0.0.1:8766`.
- Process and port verified in `SMC3.0-ict3-m15-isolated`.
- Separate runtime: `.ict3-m15-test-runtime/{data,cache,logs,output}`.
- Broker exact EUR/USD symbol: `EURUSD`, digits `5`, description `Euro vs US Dollar`.
- Test account settings: login `5059797008`, server `MetaQuotes-Demo`, terminal `C:\Program Files\MetaTrader 5\terminal64.exe`.
- Active MT5 account matched the isolated test settings. Read-only validation was used; no order or trade command was issued.
- ICT profile actually requested: `("D1","H4","H1","M15")`; no M5/M1 request or fallback.
- Live M15 open candle timestamp: `2026-12-04T23:45:00Z` / epoch `1796427900`.
- Last closed M15 bar: opens `2026-12-04T23:30:00Z` / epoch `1796427000`, closes `2026-12-04T23:45:00Z` / epoch `1796427900`.
- Live API evidence: `.ict3-m15-test-runtime/output/live-eurusd-m15.json`.
- Live chart evidence: `.ict3-m15-test-runtime/output/live-chart-m15.png`.
- Market state at inspection: Sunday `2026-12-06T20:13:53Z`; quote stale and no newly closed M15 became available after validation start.
- Live-freshness blocker: live fresh-close verification remains pending because the FX market is closed. Resume at a fresh M15 close, rebuild if needed, start port `8791`, poll `/api/ict?symbol=EURUSD&tf=M15`, require `latest_closed/asof` to advance by `900` seconds, and save the new API and chart evidence under `.ict3-m15-test-runtime/output/`.

Replay outcomes:

- Confirmed-break cutoff: `2026-11-30T03:00:00Z` / epoch `1796007600`.
- MT5 D1 session: `2026-11-30`, session open `1795996800`.
- PDL: `1.09311`.
- First break close: `2026-11-30T02:30:00Z` / epoch `1796005800`.
- Accepted M15 close: `2026-11-30T02:45:00Z` / epoch `1796006700`.
- Causal M15 bearish FVG: `[1.09267,1.09279]`, confirmed `2026-11-30T03:00:00Z` / epoch `1796007600`.
- Event state at cutoff: `ACCEPTED_BREAK_WAIT_RETEST`; no retest in the exact cutoff payload.
- `entry_authorized=false`; `mode=OBSERVE_ONLY_NO_ORDER`.
- API: `.ict3-m15-test-runtime/output/confirmed-break-20261130.json`.
- Chart: `.ict3-m15-test-runtime/output/confirmed-break-chart-m15.png`.

- POI-invalidation cutoff: `2026-12-03T12:00:00Z` / epoch `1796299200`.
- MT5 D1 session: `2026-12-03`, session open `1796256000`.
- PDL: `1.08317`.
- Break close: `2026-12-03T03:15:00Z` / epoch `1796268600`; accepted `2026-12-03T03:30:00Z`.
- Causal M15 bearish FVG original bounds: `[1.08298,1.08326]`.
- Retest: `2026-12-03T03:45:00Z`.
- Final state at cutoff: `POI_INVALID`; `entry_authorized=false`; `mode=OBSERVE_ONLY_NO_ORDER`.
- API: `.ict3-m15-test-runtime/output/poi-invalidated-20261203.json`.
- Chart: `.ict3-m15-test-runtime/output/poi-invalidated-chart-m15.png`.

Closeout:

- No server, scheduled task, snapshot, order, commit, push, merge, or account-setting change was performed.
- The original workspace was not edited and remains separately dirty.
- The test instance was stopped; no listener remains on `127.0.0.1:8791`.
