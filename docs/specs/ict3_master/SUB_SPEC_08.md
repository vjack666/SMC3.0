# SUB-SPEC 08 — SNAPSHOT PUBLICATION PIPELINE

## Objective

Maintain reliable technical publication for London and New York.

## Tasks

- Keep London and New York in their existing runners. Pin the canonical journal identity across capture and analysis. Deny scoped MT5 capture on canonical paths and preserve verified immutable retries.
- Preserve compact snapshot size limits.
- Preserve optimized event-array deduplication.
- Verify lifecycle consistency.
- Verify complete instrument coverage.
- Separate technical cutoff, capture, generation, validation, publication and verification timestamps.
- Publish immutable session snapshots.
- Verify manifest integrity remotely.
- Maintain independent session pointers where necessary.
- Prevent stale index promotion.
- Prevent failed or incomplete snapshot promotion.
- Preserve MANUAL_RECOVERY classification.
- Verify authorized GitHub publication.
- Test concurrent repository changes and interrupted publication.
- Verify automatic recovery.
- Document all publication evidence.

## London schedule

- 08:15 Europe/London: technical cutoff.
- 08:20 Europe/London: producer.
- Before 08:40 Europe/London: verified publication.
- 08:40 Europe/London: GPT consumer.

Preserve GMT/BST handling.

Audit and preserve the existing authorized New York schedule.

Do not invent or change session schedules without justification and authorization.

## Acceptance criteria

Each consumer receives a fresh, valid, session-specific snapshot.

The latest pointer must never substitute a previous session for missing current evidence.

---

## Audit record

- **Owner:** C
- **Dependencies:** 01,02,03
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Existing implementation and verified capabilities:** canonical daily London and New York capture annotate the manifest with `feed_provenance`. Keep the December 2 London delivery as prior pinned evidence. A fresh New York publication and a separately authorized, segregated demo publication remain pending.
- **Missing functionality:** inventory and test against the required tasks above; an undocumented result is not a pass.
- **Automated tests:** record executed suites, outcomes and mandatory skips in [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md).
- **Production verification:** record the dated live run and artifact separately from tests and isolated replay.

