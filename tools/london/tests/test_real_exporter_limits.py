"""Regression tests against the actual London exporter and publisher."""
import json
import sys
from pathlib import Path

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


def test_index_links_to_existing_analysis_document():
    result = export_london.reading_index(["XAUUSD", "EURUSD"])
    assert "[EURUSD](instruments/EURUSD/analysis.md)" in result
    assert result.index("EURUSD") < result.index("XAUUSD")


def test_publisher_uses_isolated_index_and_never_includes_local_files(monkeypatch, tmp_path):
    import subprocess

    git = publish_london.git_executable()
    work = tmp_path / "work"
    remote = tmp_path / "remote.git"
    def g(*args):
        return subprocess.run([git, *map(str, args)], check=True,
                              capture_output=True, text=True).stdout.strip()
    g("init", "-q", "-b", "main", work)
    g("init", "-q", "--bare", remote)
    g("-C", work, "config", "user.name", "Offline fixture")
    g("-C", work, "config", "user.email", "fixture@example.invalid")
    (work / "tracked.txt").write_text("remote")
    g("-C", work, "add", "tracked.txt")
    g("-C", work, "commit", "-qm", "remote base")
    parent = g("-C", work, "rev-parse", "HEAD")
    g("-C", work, "push", remote, "HEAD:refs/heads/main")
    g("-C", work, "switch", "-qc", "local-work")
    (work / "only-local.txt").write_text("not for publishing")
    g("-C", work, "add", "only-local.txt")
    g("-C", work, "commit", "-qm", "private local commit")
    head = g("-C", work, "rev-parse", "HEAD")
    (work / "staged.txt").write_text("untouched")
    g("-C", work, "add", "staged.txt")
    (work / "tracked.txt").write_text("unrelated work in progress")
    user_index = (work / ".git" / "index").read_bytes()
    (work / "snapshot.json").write_text("{}")
    original = publish_london.run
    url = f"https://github.com/{publish_london.REPO_SLUG}.git"
    def local_only(cmd, **kwargs):
        cmd = [str(remote) if a == url else a for a in cmd]
        assert not any("://" in a for a in cmd)
        return original(cmd, **kwargs)
    monkeypatch.setattr(publish_london, "run", local_only)
    # Larger than the Windows command-line limit even without quoting.
    paths = ["snapshot.json"]
    (work / "archive").mkdir()
    for i in range(360):
        rel = f"archive/{i:03d}_" + "x" * 83 + ".json"
        (work / rel).write_text("{}")
        paths.append(rel)
    assert sum(map(len, paths)) > 32_767
    sha = publish_london.push_paths(work, paths, "fixture snapshot")
    assert g("--git-dir", remote, "ls-tree", "-r", "--name-only", sha).splitlines() == sorted(
        paths + ["tracked.txt"])
    assert g("--git-dir", remote, "show", f"{sha}:tracked.txt") == "remote"
    assert g("--git-dir", remote, "rev-parse", f"{sha}^") == parent
    assert g("-C", work, "rev-parse", "HEAD") == head
    assert g("-C", work, "branch", "--show-current") == "local-work"
    assert (work / ".git" / "index").read_bytes() == user_index
    assert (work / "tracked.txt").read_text() == "unrelated work in progress"
    assert publish_london.push_paths(work, ["snapshot.json"], "retry") == sha


def test_publisher_refuses_path_outside_scope_before_git(monkeypatch, tmp_path):
    def unexpected(*args, **kwargs):
        pytest.fail("Git must not run for an escaped path")
    monkeypatch.setattr(publish_london, "run", unexpected)
    for path in ("../outside.json", str(tmp_path / "absolute.json")):
        with pytest.raises(ValueError, match="fuera"):
            publish_london.push_paths(tmp_path, [path], "fixture")



def test_london_duplicate_window_preserves_each_cut():
    import run_daily
    for cutoff in (100000, 100900):
        assert run_daily.scheduled_reason(cutoff - 1, cutoff) == "TOO_EARLY"
        assert run_daily.scheduled_reason(cutoff + 300, cutoff) is None
        assert run_daily.scheduled_reason(cutoff + 3900, cutoff) == "OUTSIDE_SCHEDULE_WINDOW"


def test_latest_pointer_is_reserved_for_0815_cut():
    import run_daily
    assert run_daily.latest_index_eligible(15)
    assert not run_daily.latest_index_eligible(30)


def test_london_reuses_verified_snapshot_without_mt5_or_remote(monkeypatch, tmp_path):
    import run_daily
    import json

    date = "2026-11-30"
    cutoff = run_daily.london_window.resolve_cutoff(date, minute=15)["cutoff_utc_epoch"]
    (tmp_path / ".git").mkdir()
    root = tmp_path / run_daily.BASE / "snapshots" / date / "london_0815"
    root.mkdir(parents=True)
    validation = json.dumps({"status": "PASS", "ok": True}).encode()
    (root / "validation.json").write_bytes(validation)
    manifest = {"london_date": date, "snapshot_cutoff_utc": cutoff,
                "broker_clock_offset_seconds": 7200, "snapshot_id": "fixture",
                "validation_ok": True, "validation_status": "PASS", "file_count": 1,
                "run_log_note": "external",
                "files": [{"path": "validation.json", "bytes": len(validation),
                           "sha256": export_london.sha256_lf(validation)}]}
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (root / "run_log.json").write_text("unchanged", encoding="utf-8")
    def unexpected(*args, **kwargs):
        pytest.fail("validated local retry cannot recapture or publish with --no-publish")
    monkeypatch.setattr(export_london, "load_engine", unexpected)
    monkeypatch.setattr(publish_london, "push_folder", unexpected)
    monkeypatch.setattr(run_daily, "run_pytest_invariants", lambda: {"ok": True})
    args = ["--repo", str(tmp_path), "--date", date, "--no-publish"]
    assert run_daily.main(args) == 0
    assert (root / "run_log.json").read_text() == "unchanged"
    (root / "unlisted.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit, match="archivos ajenos"):
        run_daily.main(args)


@pytest.mark.parametrize("account_matches", [True, False])
def test_london_capture_pins_journal_identity_through_freshness_and_analysis(
    monkeypatch, tmp_path, account_matches
):
    from contextlib import contextmanager
    from types import SimpleNamespace
    import run_daily

    calls = []
    mt5 = object()
    initialized_settings = []
    settings = {"fixture": "initial feed"}
    date = "2026-11-30"
    (tmp_path / ".git").mkdir()

    def config():
        calls.append("config")
        return settings

    @contextmanager
    def connection(capture_settings):
        calls.append("connection")
        initialized_settings.append(capture_settings)
        assert capture_settings == settings
        if not account_matches:
            raise RuntimeError("MT5 account mismatch")
        yield

    def freshness(api, cutoff, symbols, **kwargs):
        calls.append("freshness")
        assert api is mt5
        assert symbols == ["EURUSD"]
        settings["fixture"] = "settings changed on disk"
        return {"broker_clock_offset_seconds": 7200, "results": {}}

    class AnalysisReached(Exception):
        pass

    def export(engine, **kwargs):
        calls.append("analysis")
        assert kwargs["capture_settings"] is initialized_settings[0]
        assert kwargs["capture_settings"] == {"fixture": "initial feed"}
        assert kwargs["broker_offset"] == 7200
        raise AnalysisReached

    engine = SimpleNamespace(config=config, MT5_SYMBOLS=("EURUSD",))
    monkeypatch.setattr(export_london, "load_engine", lambda path: engine)
    monkeypatch.setattr(export_london, "export_snapshot", export)
    monkeypatch.setattr(run_daily.freshness, "build_report", freshness)
    monkeypatch.setitem(sys.modules, "diario",
                        SimpleNamespace(connection=connection, mt5=mt5))

    args = ["--repo", str(tmp_path), "--date", date, "--no-publish"]
    if account_matches:
        with pytest.raises(AnalysisReached):
            run_daily.main(args)
        assert calls == ["config", "connection", "freshness", "analysis"]
    else:
        with pytest.raises(RuntimeError, match="MT5 account mismatch"):
            run_daily.main(args)
        assert calls == ["config", "connection"]
        assert not (tmp_path / "reports").exists()


def test_linked_analysis_only_elides_exact_duplicate_event_payloads():
    import copy
    original = {"ict3": {"events": [{"event_id": "E", "entry_authorized": False}],
                         "mode": "OBSERVE_ONLY_NO_ORDER"},
                "ict3_breaks": [{"level": 1.2}], "asof": 1800}
    baseline = copy.deepcopy(original)
    events = {"events": original["ict3"]["events"],
              "break_studies": [{"level": 1.3}]}
    result = export_london.snapshot_analysis(original, events)
    assert original == baseline
    assert result["snapshot_event_refs"] == {"ict3.events": "events.json#/events"}
    assert "events" not in result["ict3"]
    assert result["ict3_breaks"] == baseline["ict3_breaks"]
    assert result["ict3"]["mode"] == baseline["ict3"]["mode"]
    assert events["events"] == baseline["ict3"]["events"]


def test_33_symbol_duplicate_event_payload_compacts_below_32mb_without_data_loss():
    # Reproducible synthetic analogue of the 2026-12-01 failure: the same
    # detailed event arrays are present in analysis.json and events.json.
    files = {}
    symbols = [f"SYM{i:02d}" for i in range(33)]
    for symbol in symbols:
        events = {
            "events": [{"event_id": f"{symbol}-E{i:03d}", "entry_authorized": False,
                        "decision_trace": "e" * 600} for i in range(100)],
            "break_studies": [{"study_id": f"{symbol}-B{i:03d}", "evidence": "b" * 400}
                              for i in range(50)],
        }
        analysis = {"ict3": {"mode": "OBSERVE_ONLY_NO_ORDER", "events": events["events"]},
                    "ict3_breaks": events["break_studies"], "engine_payload": "a" * 100_000}
        base = f"instruments/{symbol}/"
        files[base + "analysis.json"] = export_london.json_bytes(analysis)
        files[base + "events.json"] = export_london.json_bytes(events)
        files[base + "chart_objects.json"] = export_london.json_bytes({"objects": "c" * 500_000})
        files[base + "poi.json"] = export_london.json_bytes({"pois": "p" * 250_000})

    uncompressed = export_london.compact_size_check(files)
    assert not uncompressed["passed"]
    compacted = export_london.compact_analysis_bundle(files)
    compressed = export_london.compact_size_check(compacted)
    assert compressed["passed"]

    for symbol in symbols:
        base = f"instruments/{symbol}/"
        analysis = json.loads(compacted[base + "analysis.json"])
        events = json.loads(compacted[base + "events.json"])
        assert "events" not in analysis["ict3"]
        assert analysis["ict3"]["mode"] == "OBSERVE_ONLY_NO_ORDER"
        assert analysis["snapshot_event_refs"] == {
            "ict3.events": "events.json#/events",
            "ict3_breaks": "events.json#/break_studies",
        }
        assert len(events["events"]) == 100 and len(events["break_studies"]) == 50
        assert events["events"][0]["decision_trace"] == "e" * 600


def test_lifecycle_provenance_keeps_real_state_but_rejects_invented_evidence():
    rejected = {"zone_id": "real", "role": "not_linked", "lifecycle_state": None,
                "invalidated_at": None, "invalidation_reason": None,
                "rejected_reason": "opposite_direction"}
    candidate = {"zone_id": "real", "role": "primary", "lifecycle_state": "INVALIDATED",
                 "invalidated_at": 1800, "invalidation_reason": "closed_through"}
    events = [{"event_id": "E0", "state_time": 1700, "poi_candidates": [rejected]},
              {"event_id": "E1", "state_time": 1900, "primary_poi": "real",
               "poi_candidates": [candidate]}]
    primary = {"ict3": {"events": events}}
    doc = export_london.build_poi("EURUSD", {}, primary)
    records = [{"symbol": "EURUSD", "events": events}]
    row = doc["pois"][0]
    assert row["lifecycle_state"] == "INVALIDATED"
    assert row["invalidated_at"] == 1800
    assert row["invalidation_reason"] == "closed_through"

    def check():
        files = {"instruments/EURUSD/poi.json": export_london.json_bytes(doc)}
        return export_london.lifecycle_provenance_check(files, records)["passed"]

    assert check()
    doc["pois"][0]["lifecycle_state"] = "RETESTED"
    assert not check()
    doc["pois"][0]["lifecycle_state"] = "INVALIDATED"
    doc["pois"][0]["invalidated_at"] = 2700
    assert not check()
    doc["pois"][0]["invalidated_at"] = 1800
    doc["pois"][0]["id"] = "unknown"
    assert not check()
