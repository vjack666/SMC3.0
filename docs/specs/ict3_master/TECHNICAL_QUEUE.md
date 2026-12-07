# Technical queue · 2026-12-02

1. P0: audit the running Windows service, startup, data access and safe restart gates (A).
2. P0: reproduce the EUR/USD checkpoint coverage failure; test bounded chronological replay with historical lower-timeframe evidence on copied state (B).
3. P0: reconcile December 2 New York capture, validation, publisher and remote consumer; preserve fresh London evidence (C).
4. P1: inventory real per-timeframe evidence, chart provenance and size/cutoff constraints (C, after source audit).
5. P1/P2: audit the selected Notion destination, report idempotency, notification receipts, and thesis-outcome preservation (D).
6. Integration: combine non-overlapping tested changes, verify the integrated path, and record remaining scheduled live validations separately.

No live deploy, Windows changes, external test publication or orders were performed when opening this queue.

## Reconciliation by existing ID · 2026-12-02

| Queue item | Existing controls | Verified progress and next gate |
|---|---|---|
| 1 | SYS-01, OPS-02, OPS-03, LIFE-01 | Existing supervised service healthy on the dedicated demo. Revised worker and restart recovery still require a controlled live check. |
| 2 | EVT-01, OPS-01, OPS-05, VAL-01 | Existing resolver and replay pinning tested. The previous feed's overdue checkpoint still needs that feed's own lower-timeframe history. |
| 3–4 | POI-01, PUB-01, PUB-02, PUB-03, PUB-04 | Canonical origin verified on capture and recorded in new manifests. Dec 2 London evidence is pinned. Scoped publication, New York and complete chart coverage remain open. |
| 5 | ICT3-10 to ICT3-13, NOT-01 | Existing Notion reports read and transition/report uniqueness reviewed. Writer, actual delivery receipt and durable outcomes still pending. |
| 6 | ICT3-16 | Code and task records integrated in the existing working tree. See acceptance matrix for individual native and test evidence. |

