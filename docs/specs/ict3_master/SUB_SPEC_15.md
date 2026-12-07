# SUB-SPEC 15 — SECURITY, OPERATIONS AND OBSERVABILITY

## Objective

Protect the system and make every component auditable.

## Tasks

- Preserve OBSERVE_ONLY_NO_ORDER.
- Preserve entry_authorized=false.
- Verify that no order-execution path is introduced.
- Protect GitHub and Notion credentials.
- Protect MT5 private account information. Compare account identity and broker server privately. Use non-sensitive aliases for published evidence and verify same-session identity before accepting reads.
- Restrict lifecycle administration to authorized identities.
- Prevent arbitrary remote command execution.
- Implement structured error logging.
- Expose component health and version information.
- Monitor data freshness.
- Monitor cycle duration and resource consumption.
- Monitor snapshot size.
- Monitor publication failures.
- Monitor persistent storage integrity.
- Monitor notification failures.
- Document recovery procedures.
- Keep all trading ledgers separate. Key monitor state, notices, notes and journal by the bound account and installation. Keep the existing publication feed and its pointers separate while producer evidence pertains to that identity.
- Preserve existing 07:45 Ecuador reporting.

## Acceptance criteria

All critical services can be audited, diagnosed and recovered through authorized mechanisms.

No private credentials or account information are exposed.

---

## Audit record

- **Owner:** A e integración
- **Dependencies:** Transversal; 01,04,08,11,12 para certificar
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Existing implementation and verified capabilities:** the native read-only probe on 2026-12-02 verified that the active demo maps to the dedicated local account namespace. The configured legacy publication feed has a different identity and broker server. The account and terminal expose native trading permissions, so the application's independently observed `OBSERVE_ONLY_NO_ORDER` and `entry_authorized=false` checks remain mandatory. The native 30-day history query was readable. The EURUSD tick measured an estimated MT5 clock offset of +7,200 seconds with a normalized age of zero seconds at the sample time.
- **Missing functionality:** certify that each existing producer and consumer carries verified feed provenance before cross-session promotion or deduplication. The active demo's expected ledger path differs from the legacy demo's, but the active demo ledger was absent during the read-only check. The independent 07:45 Ecuador reporting check remains under the existing technical journal controls.
- **Automated tests:** two demo identities sharing a server and installation resolve to distinct journal, monitor, notice and note paths. The account and lifecycle subset had 39 passes and one skip requiring a live authorized Windows named-pipe session.
- **Production verification:** [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md) records the independent health check and pending restart and publication gates.

