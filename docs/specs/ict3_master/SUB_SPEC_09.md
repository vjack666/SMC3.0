# SUB-SPEC 09 — GPT TECHNICAL ANALYSIS INTERFACE

## Objective

Provide GPT with a reliable evidence contract for interpreting ICT 3.0.

## Tasks

- Define a versioned AI-readable snapshot schema.
- Document all native engine fields.
- Distinguish native outputs from derived observations.
- Include event IDs, POI IDs and evidence references.
- Expose original historical context.
- Expose pending confirmations and rejection reasons.
- Expose current lifecycle states.
- Expose session validity and expiry information.
- Expose verified chart artifacts.
- Provide efficient per-instrument access.
- Verify the consumer cutoff and match the pinned manifest to its evidence within the declared feed. `CONFIGURED_MT5_JOURNAL` records the capture binding policy; it cannot establish equivalence between two feeds. Older manifests without that field retain unverified feed provenance.
- Prevent historical data from being presented as current.
- Distinguish valid observation scenarios from historical study cases.
- Document a reusable GPT interpretation contract.

Do not claim that remote GPT can directly access the local server unless a legitimate connection has been verified.

## Acceptance criteria

GPT can explain what the market has done, why an event matters, what remains pending and what invalidates the scenario.

The explanation must remain traceable to the actual ICT engine.

---

## Audit record

- **Owner:** C
- **Dependencies:** 02,04,05,08
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Existing implementation and verified capabilities:** reconcile against the live system and pinned evidence in [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md).
- **Missing functionality:** inventory and test against the required tasks above; an undocumented result is not a pass.
- **Automated tests:** record executed suites, outcomes and mandatory skips in [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md).
- **Production verification:** record the dated live run and artifact separately from tests and isolated replay.

