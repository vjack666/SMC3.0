# C01 — Preserve and reconcile every workstream (P0)
**Maps to:** ICT-12, prerequisite for ICT-01–11. Owner: integration coordinator; independent reviewer. No dependencies.
**Goal:** account for every recoverable change, not just remote branch tips.

1. Fetch refs read-only; record UTC/Guayaquil timestamp, main, integration, local HEADs, worktree list, status including untracked files, stash inventory, reflog candidates, branch upstreams, merge-base and ahead/behind. Check independent clones/cloud handoffs only where actually accessible. Baseline (not current proof): 33 local / 34 remote branches, 10 dirty worktrees reported Dec 14; main local 23 behind. Never reset, clean, prune, delete, overwrite or force-push.
2. Make an access-controlled recovery copy of each dirty/untracked/stashed workstream before changes, verify manifest/hashes and restore test. Preserve original raw datasets byte-for-byte. Record missing sources and unavailable local access; no fake completeness.
3. Classify each branch/worktree/file change: already integrated, unique/reusable, superseded with reason, conflict, sensitive/licence restricted, missing. Compare actual diff and tests, not commit labels or counts. One owner per scope, no simultaneous writes. Retain original refs.
4. Use private storage for credentials/account data, restricted provider bytes and backups. Secret scan and rights check before any publication; never commit secrets, unrestricted dumps or unknown-licence raw data. For large files propose approved storage and manifest; no silent omission, no Git LFS purchase or public upload without approval.
5. Compare remote SHA/file inventory with each local source; prove disposition of every item, list deliberate exclusions and restore instructions. Remote tips alone do not certify PC content.

**Acceptance:** full inventory of accessible sources, all dirty changes preserved and restoration checked, no unclassified unique change, exact SHA/paths/hash evidence, no secret/data exposure, no lost files. Inaccessible required source = BLOCKED/PARTIAL; resolve via authorized local owner, not guess.
**Deliver:** inventory CSV/JSON, private backup receipt (redacted), disposition matrix, restore commands, residual blockers and owner. No production changes. Public documentation contains only sanitized evidence.
