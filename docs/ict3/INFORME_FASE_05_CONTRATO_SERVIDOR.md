# Phase 5 server contract report

## Current decision

SMC 3.0 supports `D1`, `H4`, `H1`, and `M15` only. `/api/ict` and
`ict.ict_chart` reject unsupported requests before reading MT5.

The active payload uses schema `0.3-m15`, mode `OBSERVE_ONLY_NO_ORDER`, and:

```json
{
  "authority_timeframes": ["D1", "H4", "H1", "M15"],
  "load": {
    "frames": ["D1", "H4", "H1", "M15"],
    "load_reason": "SUPPORTED_PROFILE_LOADED"
  }
}
```

## Terminal contract

An accepted break can wait for a causal POI or an M15 retest. Once an M15 retest
is observed, the flow remains observation-only. There is no additional
confirmation load, execution plan, or target policy in `ict3`.

`entry_authorized` remains false, all timestamps are checked against the
requested cutoff, and execution fields remain forbidden.

## Verification

The contract and HTTP tests cover profile shape, cutoff validation, rejection of
unsupported timeframe requests before any MT5 read, and observation-only
classification.
