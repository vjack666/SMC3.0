#!/usr/bin/env python3
"""Reclassify snapshots with no usable source data as UNRECOVERABLE.

The approved offline archive ends 2026-12-09T16:00 encoded (14:00Z real),
so the 2026-12-10 cutoffs have no source candles. Empty-shell snapshots
(exported=0 / all NO_BARS) must not claim PASS. This script:

  - writes recovery_classification.json with UNRECOVERABLE + root cause
  - sets validation.json ok=false, status=DATA_UNAVAILABLE
  - recomputes manifest.json hashes from the updated file bytes
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SNAP = ROOT / "snapshots"
TARGET_DATE = "2026-12-10"
ROOT_CAUSE = (
    "No source candles in the approved offline archive for 2026-12-10: "
    "datasets/ict3_history_2y_2024-12-09_2026-12-09 ends 2026-12-09T16:00 "
    "(MT5 encoded clock) = 2026-12-09T14:00Z real. Cutoffs have elapsed at "
    "recovery time but market data is unavailable. Escalation: data "
    "acquisition required; do NOT fabricate or substitute candles."
)


def sha256_lf(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")).hexdigest()


def jbytes(data):
    return (json.dumps(data, ensure_ascii=False, separators=(",", ":"),
                       sort_keys=True) + "\n").encode("utf-8")


def main():
    changed = []
    for session in ("ict3_london", "ict3_newyork", "ict3_asia"):
        base = SNAP / session / TARGET_DATE
        if not base.exists():
            continue
        for snap in base.iterdir():
            if not snap.is_dir() or not (snap / "manifest.json").exists():
                continue
            mpath = snap / "manifest.json"
            m = json.loads(mpath.read_text(encoding="utf-8"))

            # Determine if this is an empty shell
            exported = len(m.get("symbols_exported", []))
            cov = m.get("coverage", {})
            if session == "ict3_asia":
                c = cov.get("coverage", cov)
                empty = (c.get("COMPLETE", 0) == 0 and c.get("PARTIAL", 0) == 0
                         and c.get("NO_BARS", 0) == 33)
            else:
                empty = exported == 0

            if not empty:
                continue

            # Write classification
            cls = {
                "recovery_classification": "UNRECOVERABLE",
                "session_date": TARGET_DATE,
                "session": session,
                "snapshot_id": m.get("snapshot_id"),
                "root_cause": ROOT_CAUSE,
                "data_source_status": "NO_SOURCE_DATA",
                "invariant": "OBSERVE_ONLY_NO_ORDER",
                "note": "Empty shell retained as evidence only; NOT a valid historical replay.",
            }
            cpath = snap / "recovery_classification.json"
            cpath.write_bytes(jbytes(cls))

            # Update validation.json
            vpath = snap / "validation.json"
            if vpath.exists():
                v = json.loads(vpath.read_text(encoding="utf-8"))
                v["ok"] = False
                v["status"] = "DATA_UNAVAILABLE"
                v["recovery_classification"] = "UNRECOVERABLE"
                v["root_cause"] = ROOT_CAUSE
                vpath.write_bytes(jbytes(v))

            # Add classification to manifest and recompute all hashes
            m["recovery_classification"] = "UNRECOVERABLE"
            m["validation_status"] = "DATA_UNAVAILABLE"
            m["validation_ok"] = False
            hashed_files = {}
            for p in sorted(snap.rglob("*")):
                if not p.is_file() or p.name == "manifest.json":
                    continue
                rel = str(p.relative_to(snap)).replace("\\", "/")
                raw = p.read_bytes()
                hashed_files[rel] = {
                    "path": rel,
                    "bytes": len(raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")),
                    "sha256": sha256_lf(raw),
                }
            m["files"] = list(hashed_files.values())
            m["file_count"] = len(hashed_files)
            m["total_bytes"] = sum(e["bytes"] for e in hashed_files.values())
            mpath.write_bytes(jbytes(m))

            changed.append((session, snap.name))
            print(f"UNRECOVERABLE {session} {TARGET_DATE} {snap.name}", flush=True)

    print(f"Reclassified {len(changed)} empty-shell snapshots as UNRECOVERABLE", flush=True)


if __name__ == "__main__":
    main()
