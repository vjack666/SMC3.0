import csv
from contextlib import nullcontext
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dukascopy_ict import SCHEMA, analyze_results, source_from_archive
from dukascopy_session import FRAMES, SessionBars
import run_daily
from session_schedule import SESSIONS


def _iso(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_archive(root, cutoff):
    root.mkdir()
    coverage = []
    for symbol in ("UKOUSD", "USOUSD"):
        for frame, (_provider_tf, period) in FRAMES.items():
            grouped = {}
            current = (cutoff // period) * period
            start = current - 45 * period
            for i in range(45):
                opened = start + i * period
                month = datetime.fromtimestamp(opened, timezone.utc).strftime("%Y/%m")
                grouped.setdefault(month, []).append((opened, 80.0, 81.0, 79.0, 80.5))
            for month, rows in grouped.items():
                path = root / month / "Dukascopy" / f"{symbol}_{frame}.csv"
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("w", newline="", encoding="utf-8") as handle:
                    writer = csv.writer(handle)
                    writer.writerow(("time_epoch", "timestamp_ms", "time_utc", "open", "high", "low", "close"))
                    for opened, o, high, low, close in rows:
                        writer.writerow((opened, opened * 1000, _iso(opened), o, high, low, close))
                coverage.append({
                    "source": "Dukascopy", "symbol": symbol, "timeframe": frame,
                    "partition": month.replace("/", "-"),
                    "path": path.relative_to(root).as_posix(), "rows": len(rows),
                    "instrument": "brentcmdusd" if symbol == "UKOUSD" else "lightcmdusd",
                    "timestamp_basis": "UTC",
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                })
            coverage.append({"source": "Dukascopy", "symbol": symbol, "timeframe": frame,
                             "partition": "TOTAL", "rows": 45})
    (root / "manifest.json").write_text(json.dumps({"schema": SCHEMA, "coverage": coverage}),
                                       encoding="utf-8")
    return root


def sessions(cutoff):
    out = {}
    for frame, (_provider_tf, period) in FRAMES.items():
        opened = cutoff // period * period
        out[frame] = SessionBars(frame, (), ((opened, 80, 81, 79, 80.5, False),))
    return out


def session_evidence(cutoff, window):
    out = sessions(cutoff)
    expected = run_daily.certification.opening_seconds(window, cutoff)
    openings = tuple((opened, 80, 81, 79, 80.5, True) for opened in expected)
    current = (cutoff, 80, 81, 79, 80.5, False)
    out["M15"] = SessionBars("M15", (), (*openings, current))
    return out


def test_builds_four_frame_source_from_hash_verified_archive_and_cutoff(tmp_path):
    cutoff = 1_735_689_600
    archive = make_archive(tmp_path / "archive", cutoff)
    source = source_from_archive(archive, "UKOUSD", sessions(cutoff), cutoff)
    digits, tick, bars, spreads = source
    assert digits == 3 and tick == 0.001 and spreads == ()
    assert set(bars) == set(FRAMES)
    assert all(rows[-1][0] == cutoff for rows in bars.values())
    assert all(len(rows) == 46 for rows in bars.values())


def test_empty_d1_uses_zero_price_boundary_and_discards_archive_same_day_ohlc(tmp_path):
    cutoff = int(datetime(2026, 12, 9, 8, 15, tzinfo=timezone.utc).timestamp())
    archive = make_archive(tmp_path / "archive", cutoff)
    sessions_without_d1 = sessions(cutoff)
    sessions_without_d1["D1"] = SessionBars("D1", (), ())
    _digits, _tick, bars, _spreads = source_from_archive(
        archive, "UKOUSD", sessions_without_d1, cutoff)
    boundary = cutoff // 86400 * 86400
    marker = next(row for row in bars["D1"] if row[0] == boundary)
    assert marker == (boundary, 0.0, 0.0, 0.0, 0.0)
    assert bars["D1"][-1][0] == boundary


def test_rejects_archive_hash_mismatch(tmp_path):
    cutoff = 1_735_689_600
    archive = make_archive(tmp_path / "archive", cutoff)
    path = archive / next(item["path"] for item in json.loads((archive / "manifest.json").read_text())["coverage"]
                          if item["symbol"] == "UKOUSD" and item["timeframe"] == "M15"
                          and item["partition"] != "TOTAL")
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="DUKASCOPY_ARCHIVE_HASH_MISMATCH"):
        source_from_archive(archive, "UKOUSD", sessions(cutoff), cutoff)


def test_analyzes_all_four_frames_using_same_causal_source(tmp_path):
    cutoff = 1_735_689_600
    archive = make_archive(tmp_path / "archive", cutoff)
    seen = []

    def analyze(symbol, frame, source, asof):
        assert symbol == "USOUSD" and asof == cutoff
        assert set(source[2]) == set(FRAMES)
        assert all(max(row[0] for row in rows) <= cutoff for rows in source[2].values())
        seen.append(frame)
        return {"enabled": True, "symbol": symbol, "frame": frame, "asof": asof}

    engine = SimpleNamespace(module=SimpleNamespace(analyze_bars=analyze))
    results = analyze_results(engine, archive, "USOUSD", sessions(cutoff), cutoff)
    assert set(results) == set(FRAMES)
    assert seen == list(FRAMES)
    assert all(result["provider"] == "Dukascopy" and result["time_basis"] == "UTC (Dukascopy)"
               for result in results.values())


def test_capture_evidence_records_verified_dukascopy_profile_and_opening(tmp_path, monkeypatch):
    window = SESSIONS["london_0815"]
    day = date(2026, 12, 8)
    cutoff = int(window.cutoff(day).timestamp())
    archive = make_archive(tmp_path / "archive", cutoff)
    by_symbol = {symbol: session_evidence(cutoff, window) for symbol in ("UKOUSD", "USOUSD")}

    def fake_report(_mt5, epoch, symbols, **_kwargs):
        return {"broker_clock_offset_seconds": 0,
                "broker_clock": {"source": "disabled"},
                "results": {symbol: {frame: {"freshness_status": "SYMBOL_MISSING"}
                                     for frame in FRAMES} for symbol in symbols},
                "summary": {}}

    monkeypatch.setattr(run_daily.freshness, "build_report", fake_report)
    engine = SimpleNamespace(connection=lambda _settings: nullcontext(), mt5=object())
    _, evidence = run_daily.capture_evidence(
        engine, {}, tuple(by_symbol), window, day, cutoff,
        kind="LOCAL_DIAGNOSTIC", offset_override=0,
        dukascopy_bars=by_symbol, history_archive_root=archive,
    )
    for symbol in by_symbol:
        assert evidence["symbol_resolution.json"]["symbols"][symbol]["status"] == "RESOLVED"
        assert evidence["provider_report.json"]["symbols"][symbol]["status"] == "VERIFIED"
        assert evidence["opening_m15.json"]["symbols"][symbol]["status"] == "VERIFIED"
        assert evidence["freshness_report.json"]["results"][symbol]["M15"]["last_bar_close_epoch"] == cutoff
    assert evidence["provider_report.json"]["providers"]["Dukascopy"]["status"] == "MEASURED"


def test_capture_evidence_marks_empty_daily_session_as_partial(tmp_path, monkeypatch):
    window = SESSIONS["london_0815"]
    day = date(2026, 12, 9)
    cutoff = int(window.cutoff(day).timestamp())
    archive = make_archive(tmp_path / "archive", cutoff)
    by_symbol = {symbol: session_evidence(cutoff, window) for symbol in ("UKOUSD", "USOUSD")}
    for frames in by_symbol.values():
        frames["D1"] = SessionBars("D1", (), ())

    monkeypatch.setattr(run_daily.freshness, "build_report", lambda _mt5, _epoch, symbols, **_kwargs: {
        "broker_clock_offset_seconds": 0, "broker_clock": {"source": "disabled"},
        "results": {symbol: {} for symbol in symbols}, "summary": {}})
    engine = SimpleNamespace(connection=lambda _settings: nullcontext(), mt5=object())
    _, evidence = run_daily.capture_evidence(
        engine, {}, tuple(by_symbol), window, day, cutoff,
        kind="LOCAL_DIAGNOSTIC", offset_override=0, dukascopy_bars=by_symbol,
        history_archive_root=archive)
    duka = evidence["provider_report.json"]["providers"]["Dukascopy"]
    assert duka["status"] == "PARTIAL"
    assert duka["daily_bar_mode"]["UKOUSD"] == "ARCHIVE_CLOSED_HISTORY_WITH_UTC_BOUNDARY"
