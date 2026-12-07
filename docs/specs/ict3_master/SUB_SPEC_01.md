# SUB-SPEC 01 — SERVER INFRASTRUCTURE AND LIFECYCLE

## Objective

Make the ICT 3.0 server independently manageable, persistent and recoverable.

## Tasks

- Audit existing startup, shutdown and supervisor scripts.
- Identify the exact server process and ownership.
- Establish one canonical lifecycle manager.
- Implement START, STOP, RESTART, STATUS and HEALTH.
- Verify automatic startup after Windows login or reboot.
- Verify MT5 availability within the selected Windows session by reading the already connected terminal. Confirm installation, mode, private account identity and broker server before and after discovery. Distinguish the current monitor demo from the legacy publication identity without changing either assignment or active account.
- Implement controlled restart after validated code updates.
- Expose the active application revision through an existing or appropriately secured health interface.
- Prevent duplicate processes and port conflicts.
- Implement bounded automatic recovery after unexpected termination.
- Preserve persistent state during shutdown and restart.
- Implement rollback or safe recovery after failed deployments.
- Document authorized management operations for local AI agents.
- Resolve remaining Windows permission issues through legitimate mechanisms.

## Acceptance criteria

- Server starts automatically after the initial Windows reboot.
- Authorized agents can subsequently restart the application without rebooting Windows.
- Correct application revision is verified.
- Persistent state is restored.
- MT5 reconnects successfully to the identity assigned to each existing pipeline stage. Record catalog availability, UTC clock evidence, history coverage and unavailable capabilities by feed.
- Unrelated processes are never terminated.

If a one-time manual Windows reboot is required, prepare all files and startup configuration before requesting it.

---

## Audit record

- **Owner:** A
- **Dependencies:** —
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Existing implementation and verified capabilities:** `SYS-01`, `LIFE-01`, `OPS-02` and `OPS-03` remain in the [technical journal](../../ict3/COLA_TECNICA_CONTINUA.md). On 2026-12-02 at 15:04 UTC the existing supervisor was running, the legacy monitor task was disabled and the local health endpoint returned healthy, MT5 connected, and both observation invariants. At 15:05 UTC the native read-only probe confirmed the monitor demo's configured terminal installation, private identity and broker server. The legacy publication identity and server differed. The private legacy ledger matched its configured identity and recorded demo mode.
- **Missing functionality:** native access to the legacy demo requires a terminal connected to that identity. The new demo catalog carried 28 of 33 exact legacy symbols. Three index candidates returned two historical M15 bars each and lacked a live tick. Two oil symbols had no verified equivalent. Supervised restart and state restoration need their own evidence after integration.
- **Automated tests:** the account, health, lifecycle and supervisor-entry subset had 39 passes and one skip for a live Windows named-pipe connection. Confirmation rejects a disconnected or changed terminal even when the last account identity still matches.
- **Production verification:** [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md) distinguishes the native probe and live health from prior scheduled production and pending integration.

