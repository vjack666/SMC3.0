# ICT3 contract dictionary

## Supported profile

The only supported authority profile is `D1`, `H4`, `H1`, and `M15`.
Unsupported timeframe requests are rejected before MT5 is read.

## Top level

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | string | Current `0.3-m15` wire schema. |
| `mode` | string | Always `OBSERVE_ONLY_NO_ORDER`. |
| `authority_timeframes` | array | `["D1", "H4", "H1", "M15"]`. |
| `load.frames` | array | The exact supported profile read. |
| `load.load_reason` | string | `SUPPORTED_PROFILE_LOADED` on a successful read. |
| `events` | array | M15 causal observations. |

## Event

The event exposes daily-level identity, M15 break acceptance, causal POI
association, retest observation, state transitions, comparable observation
windows, pending M15 evidence, and `entry_authorized: false`.

The contract deliberately has no order, fill, balance, stop, target, execution,
or timeframe-confirmation fields outside this profile. Consumers must not infer
missing evidence.
