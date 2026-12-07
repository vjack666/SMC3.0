# Phase 0 Agent Registry

## Operating rules

This registry applies to the isolated worktree only:
`C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0-ict3-m15-isolated`.
No agent may edit, merge, or reconcile the original workspace
`C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0`.

Technical identifiers remain in English. Explanations in this document are
neutral Spanish. Any future implementation must preserve the read-only policy
until an explicit directive changes it.

## Roles

| Agent/role | Allowed scope | Evidence obligation | Status |
| --- | --- | --- | --- |
| `Phase0Documenter` | Baseline documents in isolated root | Cite exact paths and commands; do not add code | VALIDATED |
| `ICT3CoreMaintainer` | `ict.py`, `ict3_link.py`, `ict3_confirm.py`, `ict3_contract.py` | Run focused ICT tests and preserve causal/closed-candle invariants | NOT_STARTED |
| `TestMaintainer` | `test_ict3_*.py` | Add only tests for verified behavior; report exact counts | NOT_STARTED |
| `MT5EvidenceCollector` | `.ict3-m15-test-runtime/output/` and audit evidence | Read-only MT5 checks; record timestamps and freshness | BLOCKED |
| `ArchitectureReviewer` | Read-only review of architecture and diffs | Check paths, scope, and evidence provenance | NOT_STARTED |
| `ExecutionImplementer` | Future order/execution work only after authorization | Must define entry/stop/target/expiry and safety tests | NOT_STARTED |

## Handoff requirements

Every handoff must state:

1. Worktree path and current commit.
2. Files changed, if any.
3. Commands run and exact results.
4. Evidence source and timestamp.
5. Status using the vocabulary below.
6. Explicit blockers and unsupported claims.

## Status vocabulary

`NOT_STARTED`, `IN_PROGRESS`, `BLOCKED`, `IMPLEMENTED`, `VALIDATED`,
`REJECTED`, `INSUFFICIENT_EVIDENCE`.

## Current registry evidence

- Baseline: `ef5ecaa63fcccc951fce96d12ed9af24eeaa93a0`.
- ICT suite: `137 passed` (one upstream warning recorded by the audit).
- Static checks: `node --check app.js` and `git diff --check` passed.
- Recorded reconciliation divergence: `3 original-side / 1 isolated-side`.
- No verified real M15 historical dataset exists.
- No M5/M1 active chart requests were verified in the M15 path.
- `entry_authorized=false`; execution fields are not implemented.
