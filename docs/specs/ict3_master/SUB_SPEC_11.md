# SUB-SPEC 11 — AUTOMATIC NOTION RESEARCH LIBRARY

## Objective

Integrate the existing Notion library into the daily research workflow.

Use the already-created destination:

[https://app.notion.com/p/42a31005be7f81688d29d3af97588307](https://app.notion.com/p/42a31005be7f81688d29d3af97588307)

Preserve the existing reports and hierarchy.

## Required hierarchy

Diario de trading\
Pares seleccionados\
SYMBOL\
Informe DD-MM-YYYY · Londres\
Informe DD-MM-YYYY · Nueva York

Use native Notion subpages as folder equivalents.

## Tasks

- Inspect the existing Notion pages.
- Reuse existing symbol pages.
- Create a symbol page only when an instrument is selected.
- Do not create pages for the entire instrument catalog.
- Create one report per symbol, Ecuador date and session.
- Prevent duplicate reports by looking up the canonical symbol, Ecuador date and session in the existing hierarchy before creation and again after an uncertain write. Preserve the existing page ID across retries.
- Verify write permissions through an authorized Notion connection.
- Preserve existing page content.
- Publish detailed technical analysis.
- Publish real multi-timeframe charts.
- Publish the intraday macro thesis.
- Publish completed and pending conditions.
- Publish original event and POI identifiers.
- Publish confirmation and invalidation criteria.
- Publish verified liquidity objectives.
- Publish the GitHub snapshot and commit references with the permitted source label and UTC cutoff. For older reports with unresolved lineage, keep their original references and mark the lineage as unresolved.
- Verify that chart attachments render correctly.
- Verify the saved report remotely.
- Handle publication failures without creating duplicates.
- Support dated updates in the original report only for the matching evidence feed. If separate demo research is approved for this library, use a clearly labeled, independently keyed section on that report page. Keep the dedicated local demo out of canonical updates unless its publishing lineage is approved. Never place account login, secrets, private paths or internal account keys in Notion.

## Required report sections

1. Instrument identification.
2. Date, session and technical cutoff.
3. Executive summary.
4. D1 chart and interpretation.
5. H4 chart and interpretation.
6. H1 chart and interpretation.
7. M15 chart and interpretation.
8. M15 chart and interpretation.
9. M15 evidence when available.
10. Causal POI analysis.
11. Liquidity map.
12. Completed conditions.
13. Pending conditions.
14. Confirmation and invalidation rules.
15. Intraday macroeconomic thesis.
16. Alternative scenario.
17. Relevant economic calendar.
18. Correlated exposure.
19. Technical evidence and provenance.
20. Subsequent developments and outcome review.

## Selection policy

The technical monitor discovers all qualifying cases.

GPT may select up to three priority studies per session, based on evidence quality and analytical relevance.

This limit applies to report selection, not to market discovery or persistent monitoring.

Historical and rejected cases may be archived for educational review, but must be clearly labeled and never presented as active setups.

## Acceptance criteria

A new selected instrument automatically receives its own symbol page and session report.

Existing symbols receive new dated reports without duplicate folders.

A retry after an uncertain write resolves to the original report. The same event identity from different feeds cannot update or replace the existing thesis or evidence.

The user can understand the market thesis and technical evidence entirely from Notion.

---

## Audit record

- **Owner:** D
- **Dependencies:** 06,08,09,10
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Evidence inspected on 2026-12-02:** The connected Notion read confirmed the existing Diario de trading → Pares seleccionados hierarchy and exactly one London report for the stated Ecuador date in each inspected folder: [CADJPY](https://app.notion.com/p/42a31005be7f81adbf80fd8e093130bc), [EURNZD](https://app.notion.com/p/42a31005be7f81cbabb2c32f95d7b7ab) and [EURCAD](https://app.notion.com/p/42a31005be7f81f5a04ac314741534ca). Each cites the same pinned snapshot commit and contains an HTML level-map attachment.
- **Remaining acceptance:** Read access and attachment references are verified. Automated writes, idempotent retries, visually rendered OHLC, permissions for updates and an end-to-end lifecycle update require separate evidence. No Notion pages were changed in this audit.
- **Automated tests:** record executed suites, outcomes and mandatory skips in [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md).
- **Production verification:** record the dated live run and artifact separately from tests and isolated replay.

