"""Offline tests for the DEMO account gate and local historical recovery."""
import json
import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "london"))

import diario
import export_london
import ict
import publish_london
import run_daily


PROFILE = {"login": 123, "server": "test-server", "terminal": "test-terminal",
           "trade_mode": "DEMO"}


class FakeMT5:
    ACCOUNT_TRADE_MODE_DEMO = 0
    TIMEFRAME_D1 = "D1"
    TIMEFRAME_H4 = "H4"
    TIMEFRAME_H1 = "H1"
    TIMEFRAME_M15 = "M15"

    def __init__(self, account):
        self.account = account
        self.calls = []

    def initialize(self, *args, **kwargs):
        self.calls.append("initialize")
        return True

    def terminal_info(self):
        self.calls.append("terminal")
        return SimpleNamespace(connected=True)

    def account_info(self):
        self.calls.append("account")
        return self.account

    def shutdown(self):
        self.calls.append("shutdown")

    def symbol_info(self, symbol):
        self.calls.append("symbol")
        return SimpleNamespace(digits=5, point=0.00001, trade_tick_size=0.00001)

    def symbol_select(self, symbol, selected):
        self.calls.append("select")
        return True

    def symbol_info_tick(self, symbol):
        return SimpleNamespace(time=int(self.system_now + self.tick_offset))

    def copy_rates_from_pos(self, symbol, timeframe, position, count):
        self.calls.append(timeframe)
        return []


def account(**overrides):
    return SimpleNamespace(**({"login": PROFILE["login"], "server": PROFILE["server"],
                               "trade_mode": 0} | overrides))


def test_diario_reads_monitor_profile_only(monkeypatch):
    seen = []
    monkeypatch.setattr(diario, "read_json", lambda path: seen.append(path) or PROFILE)
    assert diario.config() == PROFILE
    assert seen == [diario.monitor_profile_path()]
    assert seen[0].name == "cuenta-monitor.json"


def test_monitor_profile_resolves_from_primary_checkout_and_worktree(tmp_path):
    primary = tmp_path / "SMC3.0"
    worktree = tmp_path / "SMC3.0.worktrees" / "ict3-integral"
    assert diario.monitor_profile_path(primary) == primary / "data" / "cuenta-monitor.json"
    assert diario.monitor_profile_path(worktree) == primary / "data" / "cuenta-monitor.json"


@pytest.mark.parametrize("account_value,profile,accepted", [
    (account(), PROFILE, True),
    (account(login=124), PROFILE, False),
    (account(server="other"), PROFILE, False),
    (account(trade_mode=2), PROFILE, False),
    (SimpleNamespace(login=123, server="test-server"), PROFILE, False),
    (account(), {**PROFILE, "trade_mode": "REAL"}, False),
    (account(), {key: value for key, value in PROFILE.items() if key != "trade_mode"}, False),
])
def test_account_gate_precedes_market_reads(monkeypatch, account_value, profile, accepted):
    fake = FakeMT5(account_value)
    monkeypatch.setattr(diario, "mt5", fake)
    if accepted:
        diario.chart(profile, "EURUSD", "M15")
        assert fake.calls[:3] == ["initialize", "terminal", "account"]
        assert diario.FRAMES["M15"] in fake.calls
    else:
        with pytest.raises(RuntimeError):
            diario.chart(profile, "EURUSD", "M15")
        assert not any(call in fake.calls for call in
                       ("symbol", "select", *diario.FRAMES.values()))


@pytest.mark.parametrize("account_value,accepted", [(account(), True),
                                                   (account(login=124), False)])
def test_engine_reads_only_authorized_timeframes(monkeypatch, account_value, accepted):
    fake = FakeMT5(account_value)
    monkeypatch.setattr(diario, "mt5", fake)
    monkeypatch.setattr(ict, "mt5", fake)
    if not accepted:
        with pytest.raises(RuntimeError):
            ict.read_bars(PROFILE, "EURUSD", ict.PROFILE)
        assert fake.calls == ["initialize", "terminal", "account", "shutdown"]
    else:
        ict.read_bars(PROFILE, "EURUSD", ict.PROFILE)
        assert fake.calls == ["initialize", "terminal", "account", "symbol", "symbol",
                              *(diario.FRAMES[frame] for frame in ("D1", "H4", "H1", "M15")),
                              "shutdown"]


def setup_recovery(monkeypatch, account_value):
    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 8, 12, 0, tzinfo=tz)

    monkeypatch.setattr(run_daily, "datetime", FixedClock)
    fake = FakeMT5(account_value)
    fake.system_now = int(FixedClock.now(timezone.utc).timestamp())
    fake.tick_offset = 7200
    monkeypatch.setattr(run_daily.freshness._time, "time", lambda: fake.system_now)
    monkeypatch.setattr(diario, "mt5", fake)
    engine = export_london.synthetic_engine()
    engine.config = lambda: PROFILE
    engine.connection = diario.connection
    engine.mt5 = fake
    engine.account_guard_errors = (diario.MT5AccountIdentityError, diario.MT5ConnectionError)
    monkeypatch.setattr(export_london, "load_local_recovery_engine", lambda root: engine)
    monkeypatch.setattr(run_daily, "run_pytest_invariants", lambda: {"ok": True, "tail": []})
    monkeypatch.setattr(publish_london, "push_folder", lambda *a, **k: pytest.fail("published"))
    return fake


def assert_complete_manifest(snapshot):
    manifest = json.loads((snapshot / "manifest.json").read_text(encoding="utf-8"))
    entries = {entry["path"]: entry for entry in manifest["files"]}
    physical = {
        path.relative_to(snapshot).as_posix()
        for path in snapshot.rglob("*")
        if path.is_file() and path.name != "manifest.json"
    }
    assert physical == set(entries)
    assert manifest["file_count"] == len(physical)
    assert manifest["total_bytes"] == sum(len((snapshot / path).read_bytes()) for path in physical)
    for path, entry in entries.items():
        data = (snapshot / path).read_bytes().replace(b"\r\n", b"\n")
        assert entry["bytes"] == len(data)
        assert entry["sha256"] == hashlib.sha256(data).hexdigest()
    return manifest


def test_snapshot_global_discloses_self_exclusion_and_manifest_count(tmp_path):
    cutoff = export_london.expected_cutoff("2026-11-27")
    bundle = export_london.build_bundle(
        export_london.synthetic_engine(), cutoff=cutoff, london_date="2026-11-27",
        out_dir=tmp_path / "snapshot", symbols=["EURUSD"], broker_offset=7200,
    )
    manifest = bundle["manifest"]
    entries = {entry["path"]: entry for entry in manifest["files"]}
    snapshot_entry = entries["snapshot_global.md"]
    text = bundle["files"]["snapshot_global.md"].decode("utf-8")
    expected_line = (
        "- hashes: SHA-256 over LF-normalized bytes; report totals exclude "
        "`snapshot_global.md` itself: "
        f"{manifest['file_count'] - 1} files, "
        f"{manifest['total_bytes'] - snapshot_entry['bytes']} bytes. "
        f"Full `manifest.json` entry count: {manifest['file_count']} files, including "
        "`snapshot_global.md` (see `manifest.json`)."
    )
    assert expected_line in text


def test_recovery_rejects_bad_account_before_freshness(monkeypatch, tmp_path):
    (tmp_path / ".git").write_text("gitdir: fixture", encoding="utf-8")
    fake = setup_recovery(monkeypatch, account(trade_mode=2))
    with pytest.raises(RuntimeError, match="DEMO"):
        run_daily.main(["--repo", str(tmp_path), "--date", "2026-12-08", "--offset", "7200",
                        "--symbols", "EURUSD", "--historical-recovery", "--no-publish"])
    assert fake.calls == ["initialize", "terminal", "account", "shutdown"]
    assert not (tmp_path / "reports").exists()


def test_recovery_stops_if_account_changes_after_freshness(monkeypatch, tmp_path):
    (tmp_path / ".git").write_text("gitdir: fixture", encoding="utf-8")
    fake = setup_recovery(monkeypatch, account())
    engine = export_london.load_local_recovery_engine(tmp_path)

    def chart(*args):
        fake.account = account(login=124)
        with diario.connection(PROFILE):
            pytest.fail("mismatched account was accepted")

    engine.ict_chart = chart
    with pytest.raises(RuntimeError, match="account verification failed"):
        run_daily.main(["--repo", str(tmp_path), "--date", "2026-12-08", "--offset", "7200",
                        "--symbols", "EURUSD", "--historical-recovery", "--no-publish"])
    assert fake.calls[-4:] == ["initialize", "terminal", "account", "shutdown"]
    assert not (tmp_path / "reports").exists()


def test_recovery_does_not_save_empty_attempt(monkeypatch, tmp_path):
    (tmp_path / ".git").write_text("gitdir: fixture", encoding="utf-8")
    setup_recovery(monkeypatch, account())
    engine = export_london.load_local_recovery_engine(tmp_path)
    engine.ict_chart = lambda *args: {"enabled": False}
    with pytest.raises(SystemExit, match="ningún símbolo"):
        run_daily.main(["--repo", str(tmp_path), "--date", "2026-12-08", "--offset", "7200",
                        "--symbols", "EURUSD", "--historical-recovery", "--no-publish"])
    assert not (tmp_path / "reports").exists()


def test_recovery_is_unique_local_and_preserves_cutoff_and_canonical(monkeypatch, tmp_path):
    (tmp_path / ".git").write_text("gitdir: fixture", encoding="utf-8")
    fake = setup_recovery(monkeypatch, account())
    base = tmp_path / "reports" / "ict3_london"
    canonical = base / "snapshots" / "2026-12-08" / "london_0815"
    canonical.mkdir(parents=True)
    (canonical / "manifest.json").write_bytes(b"failed original")
    (base / "latest.json").write_bytes(b"original latest")
    args = ["--repo", str(tmp_path), "--date", "2026-12-08", "--offset", "7200",
            "--symbols", "EURUSD", "--historical-recovery", "--no-publish"]
    assert run_daily.main(args) == 0
    assert run_daily.main(args) == 0
    attempts = sorted(canonical.parent.glob("local_recovery_*"))
    assert len(attempts) == 2
    assert (canonical / "manifest.json").read_bytes() == b"failed original"
    assert (base / "latest.json").read_bytes() == b"original latest"
    assert [call for call in fake.calls if call in ("D1", "H4", "H1", "M15")] == [
        "D1", "H4", "H1", "M15", "D1", "H4", "H1", "M15"]
    for path in attempts:
        manifest = assert_complete_manifest(path)
        run_log_entry = next(item for item in manifest["files"]
                             if item["path"] == "run_log.json")
        assert run_log_entry["bytes"] == len((path / "run_log.json").read_bytes())
        metadata = json.loads((path / "recovery_metadata.json").read_text(encoding="utf-8"))
        assert manifest["snapshot_cutoff_guayaquil"].startswith("2026-12-08T03:15:00")
        assert manifest["generated_at_utc_iso"] == "2026-12-08T12:00:00Z"
        assert manifest["generated_at_utc"] > manifest["snapshot_cutoff_utc"]
        assert metadata["generated_at_utc"] == manifest["generated_at_utc"]
        assert metadata["kind"] == "LOCAL_HISTORICAL_RECOVERY"
        assert metadata["publication"] == "DISABLED"
        assert metadata["broker_clock_provenance"] == "LIVE_TICK_VERIFIED_SAME_DATE"
        assert metadata["broker_clock_evidence"] == {
            "source": "max_last_tick_time",
            "offset_seconds_raw": 7200,
            "offset_seconds": 7200,
            "symbols_used": 1,
            "reference_symbol": "EURUSD",
            "system_utc_epoch": fake.system_now,
            "provenance": "LIVE_TICK_VERIFIED_SAME_DATE",
        }


def test_recovery_runs_invariants_before_building_bundle(monkeypatch, tmp_path):
    (tmp_path / ".git").write_text("gitdir: fixture", encoding="utf-8")
    setup_recovery(monkeypatch, account())
    events = []
    original_build = export_london.build_bundle
    monkeypatch.setattr(run_daily, "run_pytest_invariants",
                        lambda: events.append("invariants") or {"ok": True, "tail": []})
    monkeypatch.setattr(
        export_london, "build_bundle",
        lambda *args, **kwargs: events.append("build") or original_build(*args, **kwargs),
    )

    assert run_daily.main([
        "--repo", str(tmp_path), "--date", "2026-12-08", "--offset", "7200",
        "--symbols", "EURUSD", "--historical-recovery", "--no-publish",
    ]) == 0
    assert events == ["invariants", "build"]
    snapshot = next(
        (tmp_path / "reports" / "ict3_london" / "snapshots" / "2026-12-08")
        .glob("local_recovery_*")
    )
    assert_complete_manifest(snapshot)


def test_recovery_rejects_clock_offset_mismatch(monkeypatch, tmp_path):
    (tmp_path / ".git").write_text("gitdir: fixture", encoding="utf-8")
    fake = setup_recovery(monkeypatch, account())
    fake.tick_offset = 1800
    with pytest.raises(SystemExit, match="igual al offset"):
        run_daily.main(["--repo", str(tmp_path), "--date", "2026-12-08", "--offset", "7200",
                        "--symbols", "EURUSD", "--historical-recovery", "--no-publish"])
    assert not (tmp_path / "reports").exists()


def test_recovery_rejects_different_utc_date(monkeypatch, tmp_path):
    (tmp_path / ".git").write_text("gitdir: fixture", encoding="utf-8")
    fake = setup_recovery(monkeypatch, account())
    fake.system_now -= 86400
    with pytest.raises(SystemExit, match="fecha UTC"):
        run_daily.main(["--repo", str(tmp_path), "--date", "2026-12-08", "--offset", "7200",
                        "--symbols", "EURUSD", "--historical-recovery", "--no-publish"])
    assert not (tmp_path / "reports").exists()


@pytest.mark.parametrize("missing", ["--no-publish", "--date", "--offset"])
def test_recovery_requires_all_safety_flags(monkeypatch, tmp_path, missing):
    args = ["--repo", str(tmp_path), "--historical-recovery", "--no-publish",
            "--date", "2026-12-08", "--offset", "7200"]
    index = args.index(missing)
    del args[index:index + (1 if missing == "--no-publish" else 2)]
    monkeypatch.setattr(export_london, "load_local_recovery_engine",
                        lambda *a: pytest.fail("engine loaded"))
    with pytest.raises(SystemExit, match="requiere"):
        run_daily.main(args)
