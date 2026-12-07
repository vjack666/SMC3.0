import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from read_0840 import folder_for, read_report, write_report
import read_0840 as reader

DAY = "2026-11-25"
SHA = "6ed272685dfc0caca56c31826ec83873563418ef"


class FakePub:
    def __init__(self, *, ok=True, status="PASS"):
        self.ok = ok
        self.status = status

    def verify(self, repo_root, folder, sha):
        return {"ok": self.ok, "sha": sha, "files_checked": 204, "errors": [] if self.ok else ["bad.json"],
                "raw_manifest": "https://raw.githubusercontent.com/example/manifest.json"}

    def remote_bytes(self, path, sha):
        if path.endswith("manifest.json"):
            return json.dumps({"snapshot_id": "london0830_fake", "symbols_exported": ["EURUSD", "EURCAD"]}).encode()
        if path.endswith("validation.json"):
            return json.dumps({"status": self.status, "ok": self.status == "PASS"}).encode()
        if path.endswith("opening_m15.json"):
            return json.dumps({"per_symbol": {"EURUSD": {}, "EURCAD": {}}}).encode()
        raise KeyError(path)


@pytest.fixture
def fake_pub(monkeypatch):
    pub = FakePub()
    monkeypatch.setattr(reader.pub, "verify", pub.verify)
    monkeypatch.setattr(reader.pub, "remote_bytes", pub.remote_bytes)
    return pub


def test_folder_is_dated_0830():
    assert folder_for(DAY, 30) == f"reports/ict3_london/snapshots/{DAY}/london_0830"


def test_read_test_logs_snapshot_and_validation(fake_pub, tmp_path):
    result = read_report(tmp_path, DAY, SHA, published_at="2026-11-25T07:50:00Z")
    assert result["mode"] == "READ_TEST"
    assert result["source_folder"].endswith("/london_0830")
    assert result["snapshot_id"] == "london0830_fake"
    assert result["manifest_ok"] is True and result["validation_ok"] is True
    assert result["delivery_verdict"] == "READ_TEST_ONLY"


def test_scheduled_on_time(fake_pub, tmp_path):
    result = read_report(tmp_path, DAY, SHA, mode="SCHEDULED", published_at="2026-11-25T07:50:00Z")
    assert result["published_before_deadline"] is True
    assert result["delivery_verdict"] == "ON_TIME_VERIFIED"


def test_scheduled_after_deadline(fake_pub, tmp_path):
    result = read_report(tmp_path, DAY, SHA, mode="SCHEDULED", published_at="2026-11-25T08:40:01Z")
    assert result["published_before_deadline"] is False
    assert result["delivery_verdict"] == "ON_TIME_NOT_VERIFIED"


def test_failed_hashes_never_verify(fake_pub, tmp_path, monkeypatch):
    fake_pub.ok = False
    result = read_report(tmp_path, DAY, SHA, mode="SCHEDULED", published_at="2026-11-25T07:50:00Z")
    assert result["manifest_ok"] is False
    assert result["delivery_verdict"] == "ON_TIME_NOT_VERIFIED"


def test_writes_readable_report(fake_pub, tmp_path):
    # The report renderer is independent of GitHub's commit metadata endpoint.
    result = read_report(tmp_path, DAY, SHA, published_at="2026-11-25T07:50:00Z")
    out = write_report(result, tmp_path)
    text = (out / "INFORME.md").read_text(encoding="utf-8")
    assert "london_0830" in text and "london0830_fake" in text
    assert json.loads((out / "lectura.json").read_text(encoding="utf-8")) == result


def test_only_0830_is_supported(fake_pub, tmp_path):
    with pytest.raises(ValueError):
        read_report(tmp_path, DAY, SHA, minute=15)
