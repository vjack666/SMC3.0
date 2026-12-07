# Fase 5: ICT3 field dictionary

The executable schema is `ict3_contract.py`; this document is its supported
summary.

## Invariants

1. Reads and chart analysis support only `D1`, `H4`, `H1`, and `M15`.
2. `ict3.mode` is `OBSERVE_ONLY_NO_ORDER`.
3. `entry_authorized` is always `false`.
4. Every event timestamp must be at or before the requested cutoff.
5. `load.frames` exactly equals the authority profile.
6. A retest is terminal M15 observation, not an entry or execution setup.

## Terminal evidence

`pending_evidence` and `wait_reason` distinguish an accepted break with no
retest from an observed M15 retest. No other timeframe is requested to complete
the event. Stop, defense, target, and execution fields are intentionally absent.
