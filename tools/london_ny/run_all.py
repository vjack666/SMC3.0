#!/usr/bin/env python3
"""Mission 4/4: run D1 → H4 → quantification with one reproducible command."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "reports" / "london_ny_replay"
SCRIPTS = ("d1_references.py", "h4_fvgs.py", "quantify.py")
OUTPUTS = ("d1_references.csv", "d1_references.json", "h4_fvgs.csv", "h4_contacts.csv",
           "h4_fvgs.json", "sessions.csv", "summary.json")


def hashes():
    result = {}
    for name in OUTPUTS:
        path = OUT / name
        if path.exists():
            result[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def run_once():
    for script in SCRIPTS:
        cmd = [sys.executable, str(HERE / script)]
        print("RUN", script, flush=True)
        completed = subprocess.run(cmd, capture_output=True, text=True)
        print(completed.stdout.strip()[:500], flush=True)
        if completed.returncode != 0:
            print(completed.stderr[-2000:], file=sys.stderr)
            raise SystemExit(f"FAILED {script}: {completed.returncode}")


def examples():
    path = OUT / "sessions.csv"
    if not path.exists():
        return []
    import csv
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return [row for row in rows if row["date"] in ("2026-11-23", "2026-11-24")]


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description="London→NY replay runner; research only.")
    parser.add_argument("--repeat", action="store_true", help="run twice and compare hashes")
    args = parser.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    run_once()
    first = hashes()
    repeated = None
    if args.repeat:
        run_once()
        repeated = hashes()
    summary_path = OUT / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}
    report = {
        "schema_version": "london-ny-runner/1.0", "mode": "OBSERVE_ONLY_NO_ORDER",
        "entry_authorized": False, "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": ".venv/Scripts/python.exe tools/london_ny/run_all.py [--repeat]",
        "scripts": [str(HERE / name) for name in SCRIPTS],
        "outputs": [str(OUT / name) for name in OUTPUTS],
        "hashes": first, "repeat_hashes": repeated,
        "repeatable": None if repeated is None else first == repeated,
        "primary_verified_sessions": summary.get("primary_verified_sessions"),
        "exploratory_sessions": summary.get("exploratory_sessions"),
        "nov_23_24_examples": examples(),
        "limits": "Research only: no production, alerts, orders, deployment or GitHub push.",
    }
    (OUT / "run_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    print("OUTPUT", OUT, "repeatable", report["repeatable"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
