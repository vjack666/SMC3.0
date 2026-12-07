# ICT3 M15 Integration — Phase 0 Master Specification

## Purpose and evidence boundary

This document is the Phase 0 baseline for the isolated worktree
`C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0-ict3-m15-isolated`.
It records only evidence available in the repository and the reconciliation
record. It does not authorize orders, merge work, or change the original
workspace.

Primary evidence:

- [`ICT3_M15_INTEGRATION_AUDIT.md`](ICT3_M15_INTEGRATION_AUDIT.md)
- baseline commit `ef5ecaa63fcccc951fce96d12ed9af24eeaa93a0`
- [`ict.py`](ict.py), [`ict3_link.py`](ict3_link.py),
  [`ict3_confirm.py`](ict3_confirm.py), [`ict3_contract.py`](ict3_contract.py)
- [`test_ict3_m15_lifecycle.py`](test_ict3_m15_lifecycle.py) and the
  `test_ict3_*.py` suite
- [`datasets/eurusd_dukascopy_20y/README.md`](datasets/eurusd_dukascopy_20y/README.md)

The audit records `137 passed`, `node --check app.js` passed, and
`git diff --check` passed. Those results are recorded, not reinterpreted.

## Scope

The system is an observational ICT3 M15 integration:

1. Read D1, H4, H1, and M15 context.
2. Use closed-candle data and preserve causal POI identity.
3. Detect daily liquidity breaks and link them to M15 FVG/OB candidates.
4. Track retest and observation-window state.
5. Keep `entry_authorized=false` and `mode=OBSERVE_ONLY_NO_ORDER`.

M5/M1 are lower-timeframe confirmation concepts in the contract, but the
verified M15 chart path makes no M5/M1 active chart requests. M15 is the
execution-timeframe label in the current analysis, not an implemented order
engine.

## Explicit non-scope

- Sending orders, fills, positions, account mutations, or P&L automation.
- Treating Dukascopy data as MT5 M15 history.
- Claiming live-fresh M15 validation while the market is closed.
- Implementing `entry`, `stop`, `target`, or `expiry` execution behavior.
- Editing or merging the original workspace.

## Requirements and status

| Requirement | Status | Verified evidence |
| --- | --- | --- |
| Isolated worktree at the stated path | VALIDATED | Audit and branch identity |
| Baseline commit identity | VALIDATED | `git rev-parse HEAD` = `ef5ecaa63fcccc951fce96d12ed9af24eeaa93a0` |
| Profile requests only D1/H4/H1/M15 | VALIDATED | `ict.py:25`, lifecycle test |
| Closed-candle M15 protection | VALIDATED | `closed_frame`, lifecycle tests |
| No M5/M1 active chart request for M15 | VALIDATED | lifecycle test and audit |
| Causal POI identity retained | VALIDATED | `ict3_link.py`, lifecycle tests |
| `entry_authorized=false` / observe-only policy | VALIDATED | `ict3_contract.py`, confirmation and lifecycle tests |
| `entry`/`stop`/`target`/`expiry` implementation | NOT_STARTED | Audit explicitly says these are not implemented |
| Fresh live M15 close evidence | BLOCKED | Audit: FX market closed at validation |
| Historical MT5 M15 dataset | INSUFFICIENT_EVIDENCE | No verified real M15 historical dataset |
| Dukascopy dataset usable as M15 MT5 evidence | REJECTED | It contains EURUSD D1/H1/H4 only |
| Isolated/original reconciliation | VALIDATED | Recorded divergence: 3 original-side / 1 isolated-side |

## Status vocabulary

- `NOT_STARTED`: no implementation or verification has been established.
- `IN_PROGRESS`: work exists but is not complete or validated.
- `BLOCKED`: required evidence or prerequisite is unavailable.
- `IMPLEMENTED`: code behavior exists, without sufficient validation.
- `VALIDATED`: implementation or claim is supported by recorded evidence.
- `REJECTED`: the proposition is disproven or outside the evidence boundary.
- `INSUFFICIENT_EVIDENCE`: evidence is missing or cannot support the claim.

## Required validation commands

From the isolated root:

```powershell
cd C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0-ict3-m15-isolated
& .\.venv\Scripts\python.exe -c "import glob, pytest; raise SystemExit(pytest.main(['-q','--tb=short',*sorted(glob.glob('test_ict3_*.py'))]))"
node --check app.js
git diff --check
```

The audit records the first command as `137 passed, 1 warning`.
