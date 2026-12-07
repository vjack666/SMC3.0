# ICT 3.1 Detector and M15 Lifecycle Audit — Phase 0

## Scope

Read-only Phase 0 audit of the closed-candle ICT3 behavior in:

- `ict.py`
- `ict3_link.py`
- `ict3_confirm.py`
- `ict3_contract.py`
- `test_ict3_m15_lifecycle.py`
- `test_ict3_replay_causal.py`
- `test_ict3_causality.py`
- `test_ict3_contract_dictionary.py`

No M5/M1 or order behavior was enabled or modified.

## Verified implementation

### Closed-candle framing

`closed_frame()` requires a successor candle and exposes the closed timestamp
as `min(opened + nominal timeframe, successor time)`. An open M15 position
cannot confirm or invalidate an event.

Status: `VALIDATED`.

### Break state machine

The implementation distinguishes:

- `BREAK_CANDIDATE`
- `FAILED_BREAK`
- `ACCEPTED_BREAK_WAIT_RETEST`
- `ACCEPTANCE_LOST`
- `RETESTING_POI`
- `POI_INVALID`
- `EXPANSION_NO_ENTRY`
- `EVENT_HISTORY_UNAVAILABLE`

Acceptance requires two consecutive M15 closes outside the D1 PDH/PDL.
Status: `VALIDATED`.

### Causal POI identity

Candidate POI zones must:

- originate in M15,
- match the break direction,
- be confirmed within the cutoff,
- fall within the signal-to-acceptance causal impulse sequence.

Later zones do not replace the selected causal POI. Status: `VALIDATED`.

### Observation-only policy

Every event is forced to:

- `entry_authorized=false`
- `mode=OBSERVE_ONLY_NO_ORDER`

Status: `VALIDATED`.

## Confirmed gaps

| Gap | Status | Evidence |
| --- | --- | --- |
| Weak and strong breaks share acceptance | INSUFFICIENT_EVIDENCE | Strongness is calculated, not required |
| Retest is range overlap, not directional rejection | IMPLEMENTED gap | No confirmation state after contact |
| Entry condition | NOT_STARTED | Explicit pending evidence in payload |
| Structural stop | NOT_STARTED | Explicit pending evidence in payload |
| Target | NOT_STARTED | Explicit pending evidence in payload |
| Retest expiry | NOT_STARTED | Pending `RETEST_AGE_LIMIT_NOT_DEFINED` |
| Acceptance lost during POI confirmation | SUSPECTED defect | Requires focused reproduction |
| Single accepted break per direction/session | SUSPECTED defect | Requires focused reproduction |
| Weak break statistical advantage | INSUFFICIENT_EVIDENCE | No MT5 M15 statistical dataset |

## M5/M1 boundary

The M15 chart path requests `("D1","H4","H1","M15")` and reports M5/M1 as
not loaded. Test files may contain legacy M5/M1 confirmation objects, but
they do not establish that the live M15 chart path requests or uses M5/M1.

Status: `VALIDATED` for the M15-only chart boundary.

## Causality risks

The following behaviors require independent testing before implementation:

1. An accepted break weak under strength thresholds.
2. A POI overlap that is only wick/contact versus directional rejection.
3. Acceptance loss during the bar that confirms a POI.
4. Duplicate or reactivated events across rolling windows.
5. Prefix replay stability as the M15 window is expanded.

## Gate B status

Gate B — Detector causality and historical stability: `PARTIAL`.

Verified:

- Closed-candle M15 protection.
- Causal POI association.
- Prefix/full replay stability tests.
- Observation-only safety.

Not sufficient for statistical claims:

- No real broker M15 dataset.
- No entry, stop, target, or expiry rule.
- No independent event profitability study.
