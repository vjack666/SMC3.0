"""Correct two aggregate largest-gap fields without changing acquired CSVs."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main(archive: Path) -> None:
    archive = archive.resolve()
    manifest_path = archive / "manifest.json"
    original = manifest_path.read_bytes()
    manifest = json.loads(original.decode("utf-8-sig"))
    periods = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900}
    changes = []
    for total in manifest["coverage"]:
        if (total.get("partition") != "TOTAL" or total.get("source") != "Dukascopy"
                or total.get("timeframe") != "D1"
                or total.get("symbol") not in {"UKOUSD", "USOUSD"}):
            continue
        files = [item for item in manifest["coverage"]
                 if item.get("source") == total["source"]
                 and item.get("symbol") == total["symbol"]
                 and item.get("timeframe") == total["timeframe"]
                 and item.get("partition") != "TOTAL"]
        epochs = []
        for item in files:
            with (archive / item["path"]).open(newline="", encoding="utf-8") as handle:
                epochs.extend(int(row["time_epoch"]) for row in csv.DictReader(handle))
        epochs.sort()
        actual = max((b - a for a, b in zip(epochs, epochs[1:])), default=0)
        declared = int(total.get("largest_gap_seconds", 0))
        if declared != actual:
            total["largest_gap_seconds"] = actual
            changes.append({"provider": total["source"], "symbol": total["symbol"],
                            "timeframe": total["timeframe"], "before": declared,
                            "after": actual, "rows": len(epochs)})
    if not changes:
        raise SystemExit("No documented aggregate correction was necessary.")
    backup = archive / "manifest_acquisition_original.json"
    if backup.exists():
        raise SystemExit("Refusing to overwrite the original-manifest snapshot.")
    backup.write_bytes(original)
    corrected = (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()
    manifest_path.write_bytes(corrected)
    receipt = {
        "schema": "ict3-manifest-correction/1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "reason": "TOTAL largest_gap_seconds used a different definition than monthly entries/verifier",
        "source_csvs_changed": False,
        "original_manifest_file": backup.name,
        "original_manifest_sha256": sha(original),
        "corrected_manifest_sha256": sha(corrected),
        "changes": changes,
    }
    (archive / "manifest_correction.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    print(json.dumps(receipt, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: correct_archive_totals.py ARCHIVE")
    main(Path(sys.argv[1]))
