#!/usr/bin/env python3
"""Prepare a pre-NY watchlist draft with the SAME pure builder.

Read-only: it never contacts MT5, never publishes, and does not create or
enable any schedule. The resulting JSON is a draft for Rubén's review.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
from watchlist import build_watchlist  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Prepare a pre-NY watchlist draft with the shared pure builder.")
    parser.add_argument("--cutoff", type=int, required=True, help="pre-NY causal cutoff, UTC epoch")
    parser.add_argument("--rows", required=True, help="JSON file with the closed-observation rows")
    parser.add_argument("--previous", help="previous comparable watchlist.json (optional)")
    parser.add_argument("--broker-offset", type=int, default=0,
                        help="MT5 encoded-clock offset in seconds")
    parser.add_argument("--out", required=True, help="draft output path")
    args = parser.parse_args(argv)

    rows = json.loads(Path(args.rows).read_text(encoding="utf-8"))
    previous = None
    if args.previous:
        previous = json.loads(Path(args.previous).read_text(encoding="utf-8"))
    radar = build_watchlist(cutoff_utc=args.cutoff, symbols=rows,
                            previous=previous, source="pre_ny:draft",
                            broker_offset_seconds=args.broker_offset)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(radar, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8", newline="\n")
    print("DRAFT", out, "scenarios", len(radar["scenarios"]),
          "baseline", radar["baseline"]["status"])
    print("INACTIVE: no schedule activated, no publication, no MT5 access.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
