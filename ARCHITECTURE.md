# ICT3 M15 Integration — Architecture Baseline

## Boundary

This is the architecture observed in
`C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0-ict3-m15-isolated`.
It describes the read-only integration at Phase 0; it is not an order-system
design.

## Flow

```text
MT5 closed bars
  -> diario.py / MT5 adapter
  -> ict.py (D1/H4/H1/M15 profile and closed_frame)
  -> daily_break_studies()
  -> ict3_link.py (causal POI association and M15 state machine)
  -> ict3_confirm.py (conditional M5/M1 confirmation data)
  -> ict3_contract.py (schema and safety validation)
  -> app.js / GET /api/ict consumer
```

The M15 chart path is intentionally narrower: `ict.py:569` validates the
requested frame, reads the profile `("D1", "H4", "H1", "M15")`, and the
lifecycle test verifies that M5 is not loaded for this path.

## Components

| Component | Responsibility | Status |
| --- | --- | --- |
| `diario.py` | MT5 connection, frame mapping, workspace identity | IMPLEMENTED |
| `ict.py` | closed-bar framing, daily studies, payload, chart orchestration | VALIDATED |
| `ict3_link.py` | causal FVG/OB association and M15 windows 4/8/16/32 | VALIDATED |
| `ict3_confirm.py` | observational lower-timeframe confirmation fields | IMPLEMENTED |
| `ict3_contract.py` | schema, forbidden execution keys, observe-only invariants | VALIDATED |
| `app.js` | browser presentation and API consumption | VALIDATED |
| `test_ict3_*.py` | causal, schema, lifecycle, replay, and HTTP regression coverage | VALIDATED |
| `datasets/eurusd_dukascopy_20y` | D1/H1/H4 cloud/CI dataset | VALIDATED, not M15 evidence |

## Safety invariants

- Only closed candles can confirm state.
- `entry_authorized` is always `false`.
- `mode` is `OBSERVE_ONLY_NO_ORDER`.
- Contract forbidden keys include `entry`, `order`, `fill`, `lots`, `volume`,
  position and account-value fields.
- No order or trade command was issued during the recorded validation.

## Evidence limits

The repository verifies behavior through tests and recorded MT5 observations.
It does not verify a real historical MT5 M15 dataset. The Dukascopy files are
EURUSD D1/H1/H4 for 2006–2025; they cannot be relabeled as M15 or MT5 data.
Live fresh-close verification remains `BLOCKED` until a new M15 close is
observed and captured.

## Exact validation commands

```powershell
cd C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0-ict3-m15-isolated
& .\.venv\Scripts\python.exe -c "import glob, pytest; raise SystemExit(pytest.main(['-q','--tb=short',*sorted(glob.glob('test_ict3_*.py'))]))"
node --check app.js
git diff --check
```
