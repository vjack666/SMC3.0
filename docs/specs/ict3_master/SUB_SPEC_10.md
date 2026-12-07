# SUB-SPEC 10 — INTRADAY MACROECONOMIC THESIS

## Objective

Combine technical evidence with independently sourced macroeconomic research.

GPT is responsible for macroeconomic interpretation unless another authorized implementation is explicitly approved.

## Tasks

- Define a structured macro research contract.
- Identify the currencies relevant to each selected instrument.
- Include verified economic calendars.
- Include actual, consensus and previous values when available.
- Include central-bank policy context.
- Include monetary-policy expectations when verifiable.
- Include DXY and bond yields.
- Include equity-index sentiment.
- Include gold and oil when relevant.
- Include relevant geopolitical catalysts.
- Record source, publication timestamp and market-data timestamp.
- Distinguish information available at the original cutoff from later developments.
- Classify macro agreement, neutrality or contradiction.
- Generate a principal intraday thesis.
- Generate an alternative hypothesis.
- Identify evidence that would invalidate the thesis.
- Identify scheduled event risks.
- Identify shared currency exposure.

## Acceptance criteria

Every selected instrument report contains a coherent fundamental thesis for both currencies.

External sources are used only for macroeconomic research, never as substitutes for MT5 technical evidence.

No fabricated consensus, prices or news.

---

## Audit record

- **Owner:** D
- **Dependencies:** 09
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Evidence inspected on 2026-12-02:** Each existing London report for CADJPY, EURNZD and EURCAD contains a macro thesis, source links and a pinned 08:15 UTC technical snapshot. The read-back confirms the report contents. It does not establish when every macro input first became available.
- **Remaining acceptance:** Verify publication and observation timestamps before classifying macro inputs as available at the original cutoff. Retain unknown source times and later releases with explicit status in the subsequent update. Full recurring macro assembly was not demonstrated.
- **Automated tests:** record executed suites, outcomes and mandatory skips in [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md).
- **Production verification:** record the dated live run and artifact separately from tests and isolated replay.

