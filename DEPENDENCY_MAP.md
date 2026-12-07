# ICT3 M15 Dependency Map

## Repository map

```text
MT5
└── diario.py
    └── ict.py
        ├── daily_break_studies()
        ├── ict3_payload()
        └── ict_chart()
            └── app.js (/api/ict consumer)
                └── ict3_link.py
                    └── ict3_confirm.py (conditional lower-TF evidence)
                        └── ict3_contract.py (schema/safety validation)
```

## Evidence and dependency table

| Dependency | Upstream | Downstream | Status | Constraint |
| --- | --- | --- | --- | --- |
| MT5 closed bars | MT5 terminal/account | `diario.py`, `ict.py` | VALIDATED | Live freshness is time-dependent |
| D1/H4/H1/M15 profile | `ict.py:25` | chart and daily studies | VALIDATED | No M5/M1 request in verified M15 chart path |
| Closed-candle cutoff | `closed_frame()` | all causal analysis | VALIDATED | Open candle cannot confirm |
| Daily break event | `daily_break_studies()` | `ict3_link.py` | VALIDATED | Uses D1 level and M15 closed evidence |
| Causal POI identity | `associate_pois()` | state machine | VALIDATED | Later rolling zones cannot replace causal candidate |
| M15 observation windows | `ict3_link.py` | payload/contract | VALIDATED | 4, 8, 16, 32 bars |
| M5/M1 confirmation | `ict3_confirm.py` | contract fields | IMPLEMENTED | Not an order authorization |
| Schema safety | `ict3_contract.py` | API consumers/tests | VALIDATED | Forbidden execution keys |
| Dukascopy historical data | CSV D1/H1/H4 | replay/CI only | REJECTED as M15 evidence | Not MT5 and not M15 |
| Real historical MT5 M15 | none verified | any performance claim | INSUFFICIENT_EVIDENCE | Dataset must be supplied and provenance checked |
| Entry/stop/target/expiry execution | none | order layer | NOT_STARTED | No implementation or authorization |

## Blocked paths

- Fresh live M15 validation: `BLOCKED` while no new closed M15 is available.
- Historical M15 performance validation: `INSUFFICIENT_EVIDENCE` because no
  verified MT5 M15 dataset exists.
- Any order path: `NOT_STARTED`, and prohibited by current
  `OBSERVE_ONLY_NO_ORDER` policy.

## Commands

```powershell
cd C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0-ict3-m15-isolated
& .\.venv\Scripts\python.exe -c "import glob, pytest; raise SystemExit(pytest.main(['-q','--tb=short',*sorted(glob.glob('test_ict3_*.py'))]))"
node --check app.js
git diff --check
```
