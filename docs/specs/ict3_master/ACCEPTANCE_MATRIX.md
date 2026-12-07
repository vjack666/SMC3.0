# Acceptance matrix

IDs below identify requirement groups. Split each group into individually evidenced controls before computing any completion percentage. Replayed or mocked evidence never counts as production.

| Group | Mandatory criteria | Automated | Integrated | Production | Evidence |
|---|---|---|---|---|---|
| ICT3-01 | [Server and account identity](SUB_SPEC_01.md) | Identity/terminal drift checks passed | Dedicated demo connected | Revised restart pending | [Index](EVIDENCE_INDEX.md) |
| ICT3-02 | [ICT engine](SUB_SPEC_02.md) | Engine and symbol resolution regressions passed | Native OHLC sample | Full live chain pending | [Index](EVIDENCE_INDEX.md) |
| ICT3-03 | [Dynamic discovery](SUB_SPEC_03.md) | Resolver regressions passed | Fresh M15 for 31/33 | Two unresolved oil products | [Index](EVIDENCE_INDEX.md) |
| ICT3-04 | [Persistent monitor](SUB_SPEC_04.md) | Lower-timeframe feed pinning passed | Existing service observable | Live recovery pending | [Index](EVIDENCE_INDEX.md) |
| ICT3-05 | [OHLC evidence](SUB_SPEC_05.md) | Capture identity regressions passed | Bounded sample across six frames | Complete dedicated demo capture pending | [Index](EVIDENCE_INDEX.md) |
| ICT3-06 | [Charts](SUB_SPEC_06.md) | Dedicated end-to-end render untested | Existing level maps identified | Complete timeframe charts pending | [Index](EVIDENCE_INDEX.md) |
| ICT3-07 | [Graph](SUB_SPEC_07.md) | Rule and monitor regression passed | Local graph links audited | Cross-feed evidence join pending | [Index](EVIDENCE_INDEX.md) |
| ICT3-08 | [Snapshot publishing](SUB_SPEC_08.md) | London/NY publisher suite passed | Canonical London pointer verified | Genuine dedicated demo run pending | [Index](EVIDENCE_INDEX.md) |
| ICT3-09 | [Technical consumer](SUB_SPEC_09.md) | Capture provenance regressions passed | Canonical London consumer observed | Dedicated demo consumer pending | [Index](EVIDENCE_INDEX.md) |
| ICT3-10 | [Macro thesis](SUB_SPEC_10.md) | Demo thesis generation untested | Three canonical reports contain a thesis | Demo thesis pending | [Index](EVIDENCE_INDEX.md) |
| ICT3-11 | [Notion](SUB_SPEC_11.md) | Writer and retry untested | Three pages read in existing hierarchy | Automated write and attachment rendering pending | [Index](EVIDENCE_INDEX.md) |
| ICT3-12 | [Notifications](SUB_SPEC_12.md) | Controlled transport tests passed | Delivery receipt unverified | Real event and linked update pending | [Index](EVIDENCE_INDEX.md) |
| ICT3-13 | [Outcomes](SUB_SPEC_13.md) | Outcome automation untested | Conditional next-read notes observed | Terminal outcomes pending | [Index](EVIDENCE_INDEX.md) |
| ICT3-14 | [Replay](SUB_SPEC_14.md) | Account pinning and replay regression passed | Native history sampled | Prior-feed checkpoint replay pending | [Index](EVIDENCE_INDEX.md) |
| ICT3-15 | [Security and operations](SUB_SPEC_15.md) | Two-demo isolation and HTTP redaction passed | Existing observe-only service verified | Managed pipe and deployment verification pending | [Index](EVIDENCE_INDEX.md) |
| ICT3-16 | [End-to-end](SUB_SPEC_16.md) | 404 passed across three disjoint runs, 2 skipped | Read-only native and isolated HTTP | Pending | [Index](EVIDENCE_INDEX.md) |

### Automated validation · 2026-12-02

- Project root, collecting the existing `test_*.py` files except `test_supervisor_entry.py`: 313 passed, 2 skipped, 1 pandas deprecation warning. The skipped cases require a private MT5 OHLC archive and access to the live Windows named pipe.
- `python -m pytest -q test_supervisor_entry.py`: 3 passed. Run separately because combined collection resolves the top-level `tools` module from the vendored ICT2 package.
- `python -m pytest -o addopts= -q -rs tools/london/tests tools/ny --tb=short`: 88 passed. These tests exercise isolated publisher paths and do not constitute a live publish.
- `node --check app.js` and `git diff --check` exited successfully.
