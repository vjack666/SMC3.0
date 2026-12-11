"""Regression tests against the actual London exporter and publisher."""
import sys
import json
from pathlib import Path
from datetime import date

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export_london
import publish_london


def test_tuesday_sized_payload_preserves_budget_and_cap():
    check = export_london.compact_size_check
    assert check({"candidate": b"x" * 26_891_167})["passed"]
    maximum = export_london.MAX_COMPACT_BUNDLE_BYTES
    assert check({"candidate": b"x" * (maximum - 1)})["passed"]
    assert not check({"candidate": b"x" * maximum})["passed"]


def test_tuesday_sized_reader_and_capture_have_independent_bounded_budgets():
    sizes = [
        ("instruments/EURUSD/analysis.json", 26_891_167),
        ("instruments/EURUSD/charts/M15.png", 7_240_355),
    ]
    assert sum(size for _, size in sizes) > export_london.MAX_COMPACT_BUNDLE_BYTES
    assert export_london.payload_budget_check(sizes)["passed"]

    compact_at_limit = ("instruments/EURUSD/analysis.json", export_london.MAX_COMPACT_BUNDLE_BYTES)
    assert not export_london.payload_budget_check([compact_at_limit, sizes[1]])["passed"]
    capture_at_limit = ("instruments/EURUSD/ohlc/H4.json.gz", export_london.MAX_CAPTURE_ARTIFACT_BYTES)
    assert not export_london.payload_budget_check([sizes[0], capture_at_limit])["passed"]

    unrelated_png = ("other/charts/M15.png", sizes[1][1])
    assert not export_london.payload_budget_check([sizes[0], unrelated_png])["passed"]


def test_index_links_to_existing_analysis_document():
    result = export_london.reading_index(["XAUUSD", "EURUSD"])
    assert "[EURUSD](instruments/EURUSD/analysis.md)" in result
    assert result.index("EURUSD") < result.index("XAUUSD")


def test_mixed_provider_export_uses_each_source_clock_for_utc_annotations(tmp_path):
    from session_schedule import SESSIONS

    engine = export_london.synthetic_engine()
    window = SESSIONS["newyork_0815"]
    day = date(2026, 12, 10)
    cutoff = int(window.cutoff(day).timestamp())
    symbols = ("EURUSD", "UKOUSD")
    external = {"UKOUSD": {
        frame: engine.ict_chart({}, "UKOUSD", frame, cutoff)
        for frame in export_london.PROFILE
    }}
    routes = {
        "EURUSD": {"provider": "MetaTrader5", "provider_instrument": "EURUSD",
                   "clock_offset_seconds": 7200, "status": "ROUTED"},
        "UKOUSD": {"provider": "Dukascopy", "provider_instrument": "Brent",
                   "clock_offset_seconds": 0, "status": "VERIFIED"},
    }
    bundle = export_london.build_bundle(
        engine, cutoff=cutoff, out_dir=tmp_path, symbols=symbols,
        broker_offset=7200, window=window, provider_routes=routes,
        external_results=external,
    )
    mt5 = json.loads(bundle["files"]["instruments/EURUSD/analysis.json"])
    oil = json.loads(bundle["files"]["instruments/UKOUSD/analysis.json"])
    assert mt5["broker_clock_offset_seconds"] == 7200
    assert mt5["asof_real_utc"] == export_london.iso_utc(mt5["asof"] - 7200)
    assert oil["broker_clock_offset_seconds"] == 0
    assert oil["asof_real_utc"] == export_london.iso_utc(oil["asof"])


def test_publisher_refuses_unrelated_preexisting_staging(monkeypatch, tmp_path):
    commands = []

    def run(cmd, **kwargs):
        commands.append(cmd)
        return "example.py.backup\0" if "diff" in cmd else ""

    monkeypatch.setattr(publish_london, "run", run)
    with pytest.raises(RuntimeError, match="fuera"):
        publish_london.push_paths(tmp_path, ["example.py"], "synthetic")
    assert not any("add" in cmd or "push" in cmd for cmd in commands)


def test_publisher_refuses_unrelated_local_commits(monkeypatch, tmp_path):
    commands = []

    def run(cmd, **kwargs):
        commands.append(cmd)
        if "rev-parse" in cmd:
            return "111\n"
        if "ls-remote" in cmd:
            return "222\trefs/heads/main\n"
        return ""

    monkeypatch.setattr(publish_london, "run", run)
    with pytest.raises(RuntimeError, match="commits ajenos"):
        publish_london.push_paths(tmp_path, ["example.py"], "synthetic")
    assert not any("add" in cmd or "push" in cmd for cmd in commands)


def test_failed_push_preserves_head_and_index_and_allows_retry(monkeypatch, tmp_path):
    git = publish_london.run
    work = tmp_path / "work"
    remote = tmp_path / "remote.git"
    git(["git", "init", "-q", "-b", "main", str(work)])
    git(["git", "init", "-q", "--bare", "-b", "main", str(remote)])
    git(["git", "config", "user.name", "ICT3 regression"], cwd=work)
    git(["git", "config", "user.email", "ict3@example.invalid"], cwd=work)
    git(["git", "config", "commit.gpgSign", "false"], cwd=work)
    (work / "untouched.txt").write_text("initial\n", encoding="utf-8")
    git(["git", "add", "untouched.txt"], cwd=work)
    git(["git", "commit", "-qm", "Seed"], cwd=work)
    git(["git", "push", str(remote), "main"], cwd=work)
    initial = git(["git", "rev-parse", "HEAD"], cwd=work).strip()
    (work / "untouched.txt").write_text("unrelated\n", encoding="utf-8")
    (work / "snapshot.json").write_text("{}\n", encoding="utf-8")

    reject_push = True
    target = f"https://github.com/{publish_london.REPO_SLUG}.git"

    def local_git(command, **kwargs):
        if command[:2] == ["git", "push"] and reject_push:
            raise RuntimeError("synthetic transport failure")
        return git([str(remote) if part == target else part for part in command], **kwargs)

    monkeypatch.setattr(publish_london, "run", local_git)
    with pytest.raises(RuntimeError, match="transport failure"):
        publish_london.push_paths(work, ["snapshot.json"], "Session")
    assert git(["git", "rev-parse", "HEAD"], cwd=work).strip() == initial
    assert not git(["git", "diff", "--cached", "--name-only"], cwd=work)

    reject_push = False
    published = publish_london.push_paths(work, ["snapshot.json"], "Session")
    assert git(["git", "rev-parse", "HEAD"], cwd=work).strip() == published
    assert git(["git", "rev-parse", "refs/heads/main"], cwd=remote).strip() == published
    assert git(["git", "diff", "--name-only", initial, published], cwd=work).splitlines() == ["snapshot.json"]
    assert git(["git", "diff", "--name-only"], cwd=work).splitlines() == ["untouched.txt"]
