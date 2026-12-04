# Reproducible package receipt

## Current status

- Motor commit: `ae9062be927048c579ff7ce6fdd84f6cd793e17c`
- Packaging branch: `reproducible-ict3-mt5-20261204`
- Packaging commits: `d29facd`, `d674b78`, `ea5471f`, `295a1eb`, `c1d00c5`, `fdfd6fb`, `9301e2d`
- Tagged package commit: `9301e2d8436b951ef44bed70044391b674754164`
- Packaging tag: `reproducible-ict3-mt5-20261204`
- Engine revision: `f453bf2a9d35997cec774048a7ead25237399ac9`
- Source: MT5 demo `MetaQuotes-Demo`, account `50******08`
- Terminal: build 6368
- Dataset: EURUSD and GBPUSD, D1/H4/H1/M15/M5/M1
- Cutoff replay: `2026-12-04T20:45:00Z`

## Verified

Two offline replay runs produced the same JSON SHA-256. This establishes repeatability for these replay runs only; it does not establish equivalence with a running server or an original server response.

- EURUSD
- M15
- cutoff epoch 1796417100
- `entry_authorized=false`
- `bias=BEARISH`
- `status=WAIT_CONTEXT`
- `retest=OBSERVED`

Both run files have LF-normalized size 376,650 bytes and SHA-256 `69ce9429707217dd3e3ff50ac4b3ccc06b976f22c865c4057ebe6f833d3af8d4`.

The saved `repro/baseline_replay_copy/` artifact is labeled `NOT_ORIGINAL_REFERENCE`; it is not an original server response.

The packaged ICT 2.0 engine carries an exact `REVISION` marker and `integrity_manifest.json`. `ict.py` pins the manifest SHA-256 and validates its LF-normalized file inventory, sizes, and hashes before importing engine modules; identity does not rely on a handwritten `.git/HEAD`.

## Limitations

- The active instance-to-motor commit correspondence was not cryptographically proven.
- Detector accuracy remains pending independent rules and cases.
- Live MT5 integration was not validated in this package.
- A clean machine bootstrap was not demonstrated.
- Network isolation was not instrumented.
