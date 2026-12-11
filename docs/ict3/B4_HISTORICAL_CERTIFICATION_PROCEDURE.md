# B4 — Historical Data Certification Procedure

**Status:** Decision policy for implementation and review; this document does not certify the archive or authorize changes to production data.

## 1. Decision

Certify immutable, reproducible source segments independently. A two-year symbol/timeframe series may therefore contain accepted intervals beside intervals that require review or are rejected. Never fill a gap by interpolation, forward fill, synthetic candles, or substitution from another provider or non-identical contract. Keep MT5 and Dukascopy as separate source populations. A replay result must identify every included and excluded interval and its source.

`ACCEPTED`, `REJECTED`, and `REVIEW_REQUIRED` are assigned at `(provider, symbol, timeframe, interval)` granularity. A symbol/timeframe roll-up is `ACCEPTED` only for an explicitly bounded replay scope whose required intervals all pass; it is `REVIEW_REQUIRED` if any required interval remains unresolved; it is `REJECTED` if a required interval is structurally invalid. Report scope and counts beside every roll-up. A partial archive is never labelled complete merely because some intervals are accepted.

## 2. Evidence and immutable inputs

Resolve the active source through `datasets/ict3_history_catalog.json`. The 2024-12-09 to 2026-12-09 archive is retained unchanged at `datasets/legacy_unverified/ict3_history_2y_2024-12-09_2026-12-09/` and is not the active source. The current versioned acquisition is `datasets/ict3_history_2y_2024-12-11_2026-12-11/`. Never overwrite a dataset version, normalize its CSVs in place, merge providers, or write certification outputs into a source directory. Every new acquisition requires its own provider registry, exact tool/environment provenance, immutable manifest and hashes. Before analysis, record the resolved source path, manifest SHA-256, each data file's declared and observed SHA-256, byte length, row count, and code revision. Write derived inventories and test copies under a separate output directory.

Hash the original bytes. If line-ending or schema normalization is needed for analysis, create a derived copy outside the archive and retain both original and derived hashes, the exact transformation, and the tool revision. A normalized hash never replaces the source hash. If the original manifest does not establish a trusted baseline, report `baseline_unavailable`; a newly computed hash proves current-byte identity only, not historical provenance.

## 3. Time and session classification

Keep each timestamp in its declared source basis. For MT5, retain raw broker-clock timestamps and do not project the current broker offset backwards. Convert to UTC only where a dated historical broker offset or timezone rule is supported by evidence for the entire interval. For Dukascopy, retain its declared UTC basis. Never combine the two timelines in one series.

Classify each interval between records against a versioned, dated calendar for that provider, symbol/contract, and timeframe:

* **Expected closure:** the entire elapsed interval is explained by documented market sessions, weekends, holidays, maintenance breaks, or a documented instrument-specific schedule. It is not a data-loss gap. Preserve the calendar ID/version and explanation.
* **Unexpected gap:** one or more expected bars are absent while the applicable market calendar says trading was open. Record both boundary timestamps, expected missing-bar count where calculable, and duration. Do not infer or fabricate missing bars.
* **DST / clock transition:** use historical rules and a dated offset map. A current offset, guessed timezone, or a discontinuity in timestamps is not sufficient evidence. If wall-clock-to-UTC mapping or session alignment is ambiguous, mark the affected interval `REVIEW_REQUIRED`.
* **Unclassified interval:** if historical session/holiday evidence is unavailable or conflicts with the timestamps, classify it `REVIEW_REQUIRED`, even when its length looks like a normal weekend or closure.

The nominal candle period alone must never classify a gap as unexpected: the check must first apply the dated session calendar. Conversely, length alone must never excuse a gap as a closure.

## 4. Status rules

### `ACCEPTED`

Assign only when all applicable checks pass: provenance and contract identity are documented; timestamp basis is explicit and adequate for the claimed replay; rows are ordered and unique; OHLC values are finite and internally valid; completed-bar eligibility is proven at the replay cutoff; source-file hashes match the recorded baseline (or baseline absence is explicitly accepted for a narrowly scoped integrity-only claim, never as provenance proof); all gaps touching the interval are explained by the calendar or lie outside the bounded interval; and an offline restore/replay reproduces the same inventory and output hashes.

Acceptance applies only to the bounded interval and stated replay mode. If a strategy relies on UTC session windows, an interval with unresolved MT5 historical offset cannot be accepted for that session-aware replay, even if its raw bars are otherwise intact. A separately labelled raw-clock structural replay may be accepted only if its code and claims do not depend on UTC/session alignment.

### `REVIEW_REQUIRED`

Assign when evidence is incomplete or ambiguous but the bytes are not proven invalid: unexplained gaps, missing historical calendar or offset, uncertain broker/symbol mapping, unknown contract change, no trusted original hash baseline, unresolved close-time eligibility, or a long index outage without a same-provider, same-symbol/contract MT5 source. Keep the surrounding intact segments eligible for separate review and possible acceptance; do not make the full two-year series pass because its file hashes pass.

### `REJECTED`

Assign to the smallest affected file/interval when evidence proves it cannot support the declared claim: changed bytes against a trusted baseline, malformed/unparseable rows, conflicting duplicate timestamps, non-monotonic records that cannot be deterministically resolved without changing source data, invalid OHLC, wrong provider/contract or unapproved provider substitution, bars that are known to be incomplete at the cutoff, or an interval whose provenance is proven false. Preserve the source and report the reason. Do not delete rejected bytes.

## 5. Replay eligibility and quarantine

Replay only `ACCEPTED` intervals. Split the input at every `REVIEW_REQUIRED` or `REJECTED` interval; never let state, rolling windows, pivots, POIs, or lookahead cross a split. Exclude the unresolved gap itself and apply a deterministic warm-up quarantine on each side equal to the maximum causal lookback required by the frozen replay implementation. Record the lookback value, source code revision, and exact excluded boundaries. If the implementation has unbounded state or no defensible maximum lookback, exclude the remainder of that replay partition until an explicit reset/reseed point is verified. Resume only after warm-up bars are available and accepted.

An excluded interval contributes no bars or events to denominators, calibration, OOS, or performance summaries. Reports must include excluded interval counts and durations by reason and provider. Any summary spanning accepted segments must disclose that it is a segmented replay and cannot claim continuous two-year coverage.

## 6. Reproducible checks requested from Codex

An isolated verifier candidate and its 13 tests already exist in the local-only worktree `SMC3.0.worktrees/module3-historical-certification-20261209/` at commit `4e88fb4`; it is not among the GitHub branches reviewed below. Reuse and extend it rather than starting over. Its current responsibilities include byte hashes, schema/row checks, manifest totals, provider separation, and open-candle detection. It does not classify closures with a historical calendar, split/quarantine replay windows, or perform a restoration/replay cycle. Implement those missing parts and tests as an isolated, read-only path. Do not change production, `data/`, or the raw archive. Reproduce the existing focused tests from that worktree with:

```powershell
Set-Location C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0.worktrees\module3-historical-certification-20261209
C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0\.venv\Scripts\python.exe -m pytest -q tools\tests\test_verify_ict3_history.py
```

Expected result for the current candidate: `13 passed`. Then run the new calendar, replay-window, and offline-restoration tests described below and run the existing OOS suite. Report these separately. Do not claim a test passed unless its command and result are recorded.

The test suite must use small synthetic fixtures and a temporary directory, not redownload or rewrite the two-year archive. Include at least these deterministic cases:

1. Documented weekend/holiday/session closure is classified as expected, with zero missing-open-session bars.
2. A missing M15 bar inside a declared open session is `REVIEW_REQUIRED`; no row is inserted.
3. A 48–55 day index outage without an identical MT5 source leaves the outage and adjacent replay quarantine non-accepted, while independent clean segments remain separately classifiable.
4. DST transition with no dated historical offset map is `REVIEW_REQUIRED`; a supplied versioned map produces the same UTC conversion on repeated runs.
5. MT5 and Dukascopy records for the same alias are never merged; provider or contract substitution is `REJECTED` for the declared MT5 claim.
6. Identical duplicate rows, conflicting duplicates, descending timestamps, malformed OHLC, and a bar closing after the cutoff exercise distinct expected outcomes; no case silently repairs source bytes.
7. A modified byte against a trusted fixture manifest is detected by SHA-256; an absent trusted baseline is reported as unavailable, not silently minted as historical proof.
8. A clean interval on each side of a review gap is replayed independently; state and warm-up cannot cross the gap; the excluded interval is absent from denominators.
9. Restore from a local fixture while MT5 is unavailable and network access is disabled; repeated restore/inventory/replay outputs and hashes are byte-identical. Assert that no network/download or MT5 connection function is called.
10. Re-running certification is idempotent and leaves every source-file byte and source manifest byte unchanged.

Do not claim the 13 existing tests cover these new requirements: calendar closure classification, a proved DST map, deterministic quarantine boundaries, denominator exclusion, offline restoration, and source-byte immutability still need explicit tests. Run the existing OOS tests and report results separately from certification tests.

## 7. Previous archive disposition (read-only inspection, 2026-12-10; retained as legacy)

The preceding results apply only to the prior archive, now preserved unchanged at `datasets/legacy_unverified/ict3_history_2y_2024-12-09_2026-12-09/`. Its acquisition log remains absent, so retain `LEGACY_UNVERIFIED`; do not use it as current B4 evidence.

## 8. New versioned acquisition (2026-12-11)

The new archive covers 2024-12-11 inclusive to 2026-12-11 exclusive. It was acquired from the already-running MetaQuotes-Demo terminal in DEMO mode for 31 symbols and from Dukascopy only for Brent and WTI. It contains D1/H4/H1/M15 only. Provider versions, source code hashes, exact mapping, time basis, package integrity, checksums and the preflight are recorded in `datasets/ict3_history_2y_2024-12-11_2026-12-11/source_provenance.json`, `provider_registry.json`, `acquisition_preflight.json`, `dukascopy_cache_manifest.json` and `SHA256SUMS.txt`.

The acquisition finished with `download_status=COMPLETE`, zero retrieval errors and 3,284 CSV partitions. The verifier reports `integrity=PASS`, 2,141,039 rows and 160,005,276 source CSV bytes. Two aggregate D1 largest-gap fields were corrected in the new manifest only; the originally emitted manifest is preserved and no candle bytes changed. `coverage=PARTIAL` remains: 18,319 intervals exceed one nominal bar, 16 intervals exceed seven days in four MT5 indices, and no versioned historical provider calendar is available. Do not call this a certified strategy archive or enable real replay. See `docs/ict3/HISTORIAL_DATOS_Y_CAMBIO_PROVEEDOR.md` for the provider-change and retention procedure.
