# SUB-SPEC 13 — OUTCOME REVIEW AND RESEARCH MEMORY

## Objective

Build a historical research library that allows evaluation of ICT hypotheses.

## Tasks

- Preserve the original thesis and evidence unchanged, including feed provenance, source references and the original UTC cutoff.
- Record subsequent verified developments with observation time, UTC candle close, matching feed, event identity and stable transition identity. Append a transition once to its own history when a read or write is retried.
- Record whether the expected retest occurred.
- Record whether structural confirmation occurred.
- Record invalidation or expiry.
- Record whether published liquidity objectives were reached.
- Calculate time to retest and confirmation.
- Calculate MFE and MAE when a valid reference and sufficient data exist.
- Record spread and execution assumptions for hypothetical studies when applicable.
- Distinguish live observations, replay, hypothetical outcomes and actual trades. Keep the prior demo and dedicated demo in their existing separate account ledgers. Never carry events, outcomes, ticket identity, spread assumptions or execution data across feed boundaries.
- Compare original macro hypotheses with subsequent developments.
- Document failed hypotheses and counterexamples.
- Identify recurring setup characteristics.
- Identify recurring causes of rejection.
- Generate periodic research summaries from verified observations.
- Integrate traceable findings into the knowledge graph.

Never modify canonical strategy rules based on a small sample of successful cases.

Any future methodology change requires separate research, validation and approval.

## Acceptance criteria

Every selected case can be reviewed from its original discovery through its terminal outcome.

Identical canonical instruments, event labels or times on two feeds do not merge their outcomes. An unresolved source or missing terminal evidence leaves the outcome open without modifying the original research.

The system learns through documented evidence, not through retrospective rewriting.

---

## Audit record

- **Owner:** D
- **Dependencies:** 04,10,11,12
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Evidence inspected on 2026-12-02:** The three London research records preserve their pinned opening analysis, criteria and next-read instructions. The displayed page contents contain no dated subsequent update or terminal outcome.
- **Remaining acceptance:** Demonstrate a genuine later observation from the same feed, capture the original and appended evidence separately, and verify that retry and a similarly keyed event from the other demo leave the initial thesis intact. A local replay remains separate from live outcome evidence.
- **Automated tests:** record executed suites, outcomes and mandatory skips in [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md).
- **Production verification:** record the dated live run and artifact separately from tests and isolated replay.

