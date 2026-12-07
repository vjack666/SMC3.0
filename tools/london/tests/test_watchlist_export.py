"""Integration: watchlist.json is produced by the existing London exporter."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import export_london  # noqa: E402


def _bundle(tmp_path):
    return export_london.export_snapshot(
        export_london.synthetic_engine(),
        cutoff=export_london.expected_cutoff("2026-11-23"),
        london_date="2026-11-23",
        out_dir=str(tmp_path / "snapshot"),
    )[1]


def test_watchlist_artifact_is_written_and_hashed(tmp_path):
    bundle = _bundle(tmp_path)
    manifest = bundle["manifest"]

    assert "watchlist.json" in bundle["files"]
    entry = next(row for row in manifest["files"] if row["path"] == "watchlist.json")
    raw = (tmp_path / "snapshot" / "watchlist.json").read_bytes()
    assert entry["bytes"] == len(export_london.lf_normalize(raw))
    assert entry["sha256"] == export_london.sha256_lf(raw)
    doc = json.loads(raw.decode("utf-8"))
    assert doc["mode"] == "OBSERVE_ONLY_NO_ORDER"
    assert doc["entry_authorized"] is False


def test_watchlist_artifact_is_deterministic(tmp_path):
    first, second = _bundle(tmp_path / "a"), _bundle(tmp_path / "b")
    assert first["files"]["watchlist.json"] == second["files"]["watchlist.json"]
