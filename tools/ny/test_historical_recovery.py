import json
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "london"))

import export_london
from tools.ny import export_newyork
from tools.ny import run_daily
from motor_smc import instrumentos


PROFILE = {"login": 123, "server": "demo", "terminal": "terminal", "trade_mode": "DEMO"}
SYMBOLS = list(instrumentos.MT5_SYMBOLS)
SESSION = export_newyork.resolve_session("2026-12-08")
CUTOFF = SESSION["cutoff_utc_epoch"]
GENERATED = int(datetime(2026, 12, 8, 19, 0, tzinfo=timezone.utc).timestamp())
OFFSET = 7200


class TickMT5:
    TIMEFRAME_D1 = "D1"
    TIMEFRAME_H4 = "H4"
    TIMEFRAME_H1 = "H1"
    TIMEFRAME_M15 = "M15"

    def __init__(self, now, tick_offset=OFFSET):
        self.now = now
        self.tick_offset = tick_offset
        self.reads = []
        self.resolved = []

    def symbol_info(self, symbol):
        if symbol in ("GER30", "NDX100", "SPX500", "UKOUSD", "USOUSD"):
            return None
        aliases = {
            "DE40": ("Germany 40 Index", False, 0),
            "USTEC": ("US Tech 100 Index", False, 0),
            "US500": ("US SPX 500 Index", False, 0),
        }
        values = aliases.get(symbol, (symbol, False, 0))
        return SimpleNamespace(description=values[0], custom=values[1],
                               expiration_time=values[2])

    def symbol_select(self, symbol, selected):
        return selected

    def symbol_info_tick(self, symbol):
        self.resolved.append(symbol)
        return SimpleNamespace(time=self.now + self.tick_offset)

    def copy_rates_from_pos(self, symbol, timeframe, position, count):
        self.reads.append((symbol, timeframe, position, count))
        if timeframe != self.TIMEFRAME_M15:
            return []
        return [{
            "time": CUTOFF - 900 + OFFSET,
            "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.5,
            "tick_volume": 1, "spread": 1, "real_volume": 0,
        }]


def opening_map():
    bar = {
        "open_utc_epoch": CUTOFF - 900, "close_utc_epoch": CUTOFF,
        "open_utc": export_newyork.iso_utc(CUTOFF - 900),
        "close_utc": export_newyork.iso_utc(CUTOFF),
        "finalized": True, "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.5,
    }
    return {
        symbol: ({
            "canonical_symbol": symbol,
            "broker_symbol": instrumentos.MT5_SYMBOL_ALIASES.get(symbol, (symbol,))[0],
            "status": "VERIFIED", "bars": [bar],
        } if symbol not in export_newyork.EXPECTED_MISSING else {
            "canonical_symbol": symbol, "broker_symbol": None, "status": "MISSING",
            "reason": "SYMBOL_MISSING_VERIFIED_BROKER_MAPPING", "bars": [],
        })
        for symbol in SYMBOLS
    }


def resolution_map():
    return {
        symbol: {
            "canonical_symbol": symbol,
            "broker_symbol": None if symbol in export_newyork.EXPECTED_MISSING else
                instrumentos.MT5_SYMBOL_ALIASES.get(symbol, (symbol,))[0],
            "status": "UNAVAILABLE" if symbol in export_newyork.EXPECTED_MISSING
                else "RESOLVED",
            "reason": "SYMBOL_MISSING_VERIFIED_BROKER_MAPPING"
                if symbol in export_newyork.EXPECTED_MISSING else None,
        }
        for symbol in SYMBOLS
    }


def synthetic_engine():
    engine = export_london.synthetic_engine()
    original = engine.ict_chart

    def chart(settings, symbol, frame, cutoff=None):
        if symbol in export_newyork.EXPECTED_MISSING:
            raise RuntimeError("verified broker mapping unavailable")
        if symbol == "US30":
            result = original(settings, "EURUSD", frame, cutoff)
            result["symbol"] = "US30"
            return result
        return original(settings, symbol, frame, cutoff)

    engine.ict_chart = chart
    engine.MT5_SYMBOLS = tuple(SYMBOLS)
    engine.config = lambda: PROFILE
    return engine


def fresh_report():
    report = {
        "broker_clock": {
            "source": "max_last_tick_time",
            "system_utc_epoch": GENERATED,
            "offset_seconds_raw": OFFSET - 2,
            "offset_seconds": OFFSET,
            "symbols_used": 31,
            "reference_symbol": "EURUSD",
        },
        "results": {symbol: {} for symbol in SYMBOLS},
    }
    return report


def clock_evidence():
    clock = dict(fresh_report()["broker_clock"])
    clock["provenance"] = export_newyork.PROVENANCE
    return clock


def test_resolve_session_handles_est_and_dst():
    winter = export_newyork.resolve_session("2026-01-15")
    summer = export_newyork.resolve_session("2026-07-15")
    assert winter["open_utc"] == "2026-01-15T13:00:00+00:00"
    assert winter["cutoff_utc"] == "2026-01-15T13:15:00+00:00"
    assert winter["ny_tzname"] == "EST"
    assert summer["open_utc"] == "2026-07-15T12:00:00+00:00"
    assert summer["cutoff_utc"] == "2026-07-15T12:15:00+00:00"
    assert summer["ny_tzname"] == "EDT"


def test_opening_proof_requires_exact_closed_m15_without_lookahead():
    mt5 = TickMT5(GENERATED)
    proof = export_newyork.collect_opening_m15(mt5, "EURUSD", CUTOFF, OFFSET, GENERATED)
    assert export_newyork.opening_proof_valid(proof, CUTOFF)
    assert mt5.reads == [("EURUSD", "M15", 1, 512)]
    late = json.loads(json.dumps(proof))
    late["bars"][0]["close_utc_epoch"] = CUTOFF + 900
    late["bars"][0]["close_utc"] = export_newyork.iso_utc(CUTOFF + 900)
    assert not export_newyork.opening_proof_valid(late, CUTOFF)


def test_symbol_resolution_uses_alias_only_for_mt5_reads():
    mt5 = TickMT5(GENERATED)
    assert export_newyork.freshness.resolve_broker_symbol(mt5, "GER30") == "DE40"
    assert export_newyork.freshness.resolve_broker_symbol(mt5, "NDX100") == "USTEC"
    assert export_newyork.freshness.resolve_broker_symbol(mt5, "SPX500") == "US500"
    assert export_newyork.freshness.resolve_broker_symbol(mt5, "UKOUSD") is None
    assert export_newyork.freshness.resolve_broker_symbol(mt5, "USOUSD") is None


def test_account_guard_runs_before_freshness(monkeypatch):
    calls = []

    @contextmanager
    def rejected(settings):
        calls.append("account")
        raise RuntimeError("account is not DEMO")
        yield

    engine = SimpleNamespace(MT5_SYMBOLS=tuple(SYMBOLS), mt5=TickMT5(GENERATED),
                             connection=rejected)
    monkeypatch.setattr(export_newyork.freshness, "build_report",
                        lambda *a, **k: pytest.fail("market read before account guard"))
    with pytest.raises(RuntimeError, match="not DEMO"):
        export_newyork.collect_live_evidence(
            engine, PROFILE, SESSION, OFFSET, GENERATED)
    assert calls == ["account"]


def test_live_clock_accepts_same_date_and_rejects_offset_or_date_mismatch():
    report = fresh_report()
    assert export_newyork.verified_clock_evidence(
        report, "2026-12-08", OFFSET)["provenance"] == export_newyork.PROVENANCE
    wrong_offset = json.loads(json.dumps(report))
    wrong_offset["broker_clock"]["offset_seconds"] = 3600
    with pytest.raises(RuntimeError, match="explicit"):
        export_newyork.verified_clock_evidence(wrong_offset, "2026-12-08", OFFSET)
    wrong_date = json.loads(json.dumps(report))
    wrong_date["broker_clock"]["system_utc_epoch"] -= 86400
    with pytest.raises(RuntimeError, match="UTC date"):
        export_newyork.verified_clock_evidence(wrong_date, "2026-12-08", OFFSET)


def build_bundle(tmp_path):
    return export_newyork.build_historical_bundle(
        synthetic_engine(), PROFILE,
        tmp_path / "local_recovery_test", SESSION, generated_at=GENERATED,
        explicit_offset=OFFSET, fresh=fresh_report(), clock=clock_evidence(),
        resolution=resolution_map(), opening=opening_map())


def test_bundle_is_partial_for_exactly_two_unavailable_symbols(tmp_path):
    bundle = build_bundle(tmp_path)
    manifest = bundle["manifest"]
    validation = bundle["validation"]
    assert validation["status"] == "PARTIAL"
    assert validation["ok"] is False and validation["publishable"] is False
    assert manifest["validation_status"] == "PARTIAL"
    assert [row["symbol"] for row in manifest["symbols_unavailable"]] == [
        "UKOUSD", "USOUSD"]
    assert len(manifest["symbols_requested"]) == 33
    assert len(manifest["symbols_exported"]) == 30
    assert (len(manifest["symbols_exported"])
            + len(manifest["symbols_stale"])
            + len(manifest["symbols_unavailable"])) == 33
    assert manifest["engine_mode"] == "OBSERVE_ONLY_NO_ORDER"
    assert manifest["entry_authorized"] is False


def test_partial_bundle_is_immutable_and_does_not_mutate_latest(tmp_path):
    canonical = tmp_path / "snapshots" / "2026-12-08" / "newyork_0815"
    canonical.mkdir(parents=True)
    (canonical / "manifest.json").write_bytes(b"original")
    latest = tmp_path / "latest.json"
    latest.write_bytes(b"latest-original")
    bundle = build_bundle(tmp_path / "snapshots" / "2026-12-08")
    export_london.write_bundle(bundle, allowed_statuses=("PARTIAL",))
    assert (canonical / "manifest.json").read_bytes() == b"original"
    assert latest.read_bytes() == b"latest-original"
    assert (bundle["out_dir"] / "manifest.json").is_file()
    with pytest.raises(FileExistsError):
        export_london.write_bundle(bundle, allowed_statuses=("PARTIAL",))


@pytest.mark.parametrize("missing", ["--historical-recovery", "--no-publish", "--date", "--offset"])
def test_runner_requires_explicit_safety_flags(monkeypatch, missing, tmp_path):
    args = ["--repo", str(tmp_path), "--historical-recovery", "--no-publish",
            "--date", "2026-12-08", "--offset", "7200"]
    index = args.index(missing)
    del args[index:index + (1 if missing in {"--historical-recovery", "--no-publish"} else 2)]
    monkeypatch.setattr(export_london, "load_local_recovery_engine",
                        lambda *a: pytest.fail("engine loaded"))
    with pytest.raises(SystemExit, match="requires"):
        run_daily.main(args)

