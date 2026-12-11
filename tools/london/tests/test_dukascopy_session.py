import csv
from datetime import date, datetime, time, timezone
import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dukascopy_session as duka


def csv_file(tmp_path, rows):
    path = tmp_path / "brentcmdusd-m15-bid-session.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=("timestamp", "open", "high", "low", "close"))
        writer.writeheader()
        writer.writerows(rows)
    return path


def row(opened, price=100):
    return {"timestamp": opened * 1000, "open": price, "high": price + 1,
            "low": price - 1, "close": price + .5}


def test_fixed_symbols_and_cli_instruments():
    assert duka.INSTRUMENTS == {"UKOUSD": "brentcmdusd", "USOUSD": "lightcmdusd"}
    command = duka.command("USOUSD", "M15", date(2026, 12, 9), "npx.cmd", "temp")
    assert "dukascopy-node@1.52.0" in command
    assert command[command.index("-i") + 1] == "lightcmdusd"


def test_closed_and_open_candle_are_distinguished(tmp_path):
    cutoff = int(datetime(2026, 12, 9, 8, 30, tzinfo=timezone.utc).timestamp())
    path = csv_file(tmp_path, [row(cutoff - 900), row(cutoff)])
    bars = duka.parse_raw(path, "M15", cutoff)
    assert [bar[0] for bar in bars.closed] == [cutoff - 900]
    assert bars.opening_bar(cutoff - 900)["finalized"] is True
    assert bars.opening_bar(cutoff)["finalized"] is False


def test_missing_opening_gap_and_duplicate_fail_closed(tmp_path):
    cutoff = int(datetime(2026, 12, 9, 8, 30, tzinfo=timezone.utc).timestamp())
    path = csv_file(tmp_path, [row(cutoff - 1800), row(cutoff - 1800), row(cutoff)])
    with pytest.raises(ValueError, match="duplicate"):
        duka.parse_raw(path, "M15", cutoff)
    path = csv_file(tmp_path, [row(cutoff - 1800), row(cutoff)])
    bars = duka.parse_raw(path, "M15", cutoff)
    with pytest.raises(ValueError, match="opening"):
        bars.require_openings((cutoff - 900,))


def test_invalid_ohlc_and_provider_failure_are_reported(tmp_path):
    bad = row(1)
    bad["high"] = 0
    path = csv_file(tmp_path, [bad])
    with pytest.raises(ValueError, match="OHLC"):
        duka.parse_raw(path, "M15", 10000)

    def failed(*args, **kwargs):
        return type("Proc", (), {"returncode": 1, "stdout": "", "stderr": "offline failure"})()

    with pytest.raises(RuntimeError, match="offline failure"):
        duka.fetch_day("UKOUSD", "M15", date(2026, 12, 9), runner=failed, npx="fake")


def test_successful_fetch_uses_only_simulated_csv_and_discards_future_rows():
    day = date(2026, 12, 9)
    cutoff = int(datetime(2026, 12, 10, tzinfo=timezone.utc).timestamp())

    def simulated(args, **kwargs):
        assert kwargs["shell"] is False
        assert "dukascopy-node@1.52.0" in args
        out = Path(args[args.index("-dir") + 1])
        csv_file(out, [row(cutoff - 900), row(cutoff), row(cutoff + 900)])
        return type("Proc", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    bars = duka.fetch_day("UKOUSD", "M15", day, runner=simulated, npx="fake")
    assert [x[0] for x in bars.closed] == [cutoff - 900]
    assert [x[0] for x in bars.opened] == [cutoff - 900, cutoff]


def archive_file(root, rows, symbol="UKOUSD"):
    path = root / "2026" / "12" / "Dukascopy" / f"{symbol}_M15.csv"
    path.parent.mkdir(parents=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=("time_epoch", "timestamp_ms", "time_utc",
                                                     "open", "high", "low", "close"))
        writer.writeheader()
        for opened, price in rows:
            stamp = datetime.fromtimestamp(opened, timezone.utc).isoformat().replace("+00:00", "Z")
            writer.writerow({"time_epoch": opened, "timestamp_ms": opened * 1000,
                             "time_utc": stamp, "open": f"{price:.2f}",
                             "high": f"{price + 1:.2f}", "low": f"{price - 1:.2f}",
                             "close": f"{price + .5:.2f}"})
    raw = path.read_bytes()
    manifest = {"coverage": [{
        "source": "Dukascopy", "symbol": symbol, "timeframe": "M15",
        "path": path.relative_to(root).as_posix(), "rows": len(rows),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }]}
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return path


def test_monday_capture_skips_only_scheduled_brent_sunday_and_keeps_final_bar(tmp_path):
    cutoff = int(datetime(2026, 12, 14, 8, 15, tzinfo=timezone.utc).timestamp())
    root = tmp_path / "archive"
    archive_file(root, [(cutoff - 2700, 90), (cutoff - 1800, 91)])
    calls = []

    def fetched(symbol, frame, utc_day, *, cutoff_epoch, capture_dir):
        calls.append((symbol, utc_day))
        assert utc_day == date(2026, 12, 14)
        starts = (int(datetime(2026, 12, 14, 1, 0, tzinfo=timezone.utc).timestamp()),
                  cutoff_epoch - 900)
        opened = tuple((start, 92, 93, 91, 92.5, True) for start in starts)
        return duka.SessionBars(frame, tuple(row[:5] for row in opened), opened,
                                "monday.csv", "a" * 64, 100, 2,
                                "2026-12-14T08:16:00+00:00")

    merged, proof = duka.capture_series(root, "UKOUSD", "M15", date(2026, 12, 14),
                                        cutoff, capture_dir=tmp_path, fetcher=fetched)

    assert calls == [("UKOUSD", date(2026, 12, 14))]
    assert proof["scheduled_closed_days"] == [{
        "utc_date": "2026-12-13", "provider": "Dukascopy",
        "instrument": "brentcmdusd", "status": "SCHEDULED_CLOSED",
        "basis": "published market hours; no bar-file inference",
        "hours_source": duka.DUKASCOPY_HOURS_URL,
    }]
    assert merged.opening_bar(cutoff - 900)["finalized"] is True


def test_header_only_wti_sunday_is_not_accepted_as_market_closure(tmp_path):
    cutoff = int(datetime(2026, 12, 14, 8, 15, tzinfo=timezone.utc).timestamp())
    root = tmp_path / "archive"
    archive_file(root, [(cutoff - 2700, 80), (cutoff - 1800, 81)], symbol="USOUSD")
    calls = []

    def header_only(args, **kwargs):
        output = Path(args[args.index("-dir") + 1])
        with (output / "lightcmdusd-m15-bid-session.csv").open(
                "w", newline="", encoding="utf-8") as handle:
            csv.writer(handle).writerow(("timestamp", "open", "high", "low", "close"))
        return type("Proc", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    def empty_sunday(symbol, frame, utc_day, *, cutoff_epoch, capture_dir):
        calls.append(utc_day)
        return duka.fetch_day(symbol, frame, utc_day, runner=header_only, npx="fake",
                              cutoff_epoch=cutoff_epoch, capture_dir=capture_dir)

    with pytest.raises(RuntimeError, match="scheduled M15 open missing for USOUSD"):
        duka.capture_series(root, "USOUSD", "M15", date(2026, 12, 14),
                            cutoff, capture_dir=tmp_path, fetcher=empty_sunday)

    assert calls == [date(2026, 12, 13)]


def test_published_oil_m15_open_hours_follow_summer_and_winter_dates():
    assert duka._scheduled_open_utc("UKOUSD", date(2026, 12, 14)) == time(1)
    assert duka._scheduled_open_utc("USOUSD", date(2026, 12, 13)) == time(23)
    assert duka._scheduled_open_utc("UKOUSD", date(2026, 7, 13)) == time(0)
    assert duka._scheduled_open_utc("USOUSD", date(2026, 7, 12)) == time(22)


def test_archive_loader_verifies_manifest_hash_and_merges_live_rows(tmp_path):
    cutoff = int(datetime(2026, 12, 10, 8, 15, tzinfo=timezone.utc).timestamp())
    root = tmp_path / "archive"
    archive_file(root, [(cutoff - 2700, 100), (cutoff - 1800, 101)])
    history, chunks, digits, manifest_sha = duka.load_archive_history(
        root, "UKOUSD", "M15", cutoff)
    assert len(history) == 2 and len(chunks) == 1 and digits == 2
    assert len(manifest_sha) == 64

    def fetched(symbol, frame, utc_day, *, cutoff_epoch, capture_dir):
        start = int(datetime.combine(utc_day, datetime.min.time(), timezone.utc).timestamp())
        rows = ([(cutoff_epoch - 900, 102), (cutoff_epoch, 103)] if utc_day.day == 10
                else [(start + 23 * 3600 + 45 * 60, 101.5)])
        opened = tuple((ts, price, price + 1, price - 1, price + .5, ts + 900 <= cutoff_epoch)
                       for ts, price in rows)
        closed = tuple(row[:5] for row in opened if row[-1])
        return duka.SessionBars(frame, closed, opened, "data/raw.csv", "a" * 64, 100, 2,
                                "2026-12-10T13:16:00+00:00")

    merged, proof = duka.capture_series(root, "UKOUSD", "M15", date(2026, 12, 10),
                                        cutoff, capture_dir=tmp_path, fetcher=fetched)
    assert merged.opening_bar(cutoff - 900)["finalized"] is True
    assert proof["archive_manifest_sha256"] == manifest_sha
    assert [item["utc_date"] for item in proof["live_files"]] == ["2026-12-09", "2026-12-10"]


def test_archive_tamper_and_conflicting_live_candle_fail_closed(tmp_path):
    cutoff = int(datetime(2026, 12, 10, 8, 15, tzinfo=timezone.utc).timestamp())
    root = tmp_path / "archive"
    path = archive_file(root, [(cutoff - 900, 100)])
    path.write_text(path.read_text(encoding="utf-8") + "", encoding="utf-8")
    history, _, _, _ = duka.load_archive_history(root, "UKOUSD", "M15", cutoff)
    conflicting = [(cutoff - 900, 101, 102, 100, 101.5)]
    with pytest.raises(ValueError, match="conflict"):
        duka.merge_history_and_live(history, conflicting, "M15", cutoff)
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="hash mismatch"):
        duka.load_archive_history(root, "UKOUSD", "M15", cutoff)


def test_future_archive_rows_do_not_change_current_price_precision(tmp_path):
    cutoff = int(datetime(2026, 12, 10, 8, 15, tzinfo=timezone.utc).timestamp())
    root = tmp_path / "archive"
    path = archive_file(root, [(cutoff - 2700, 100), (cutoff + 900, 100)])
    lines = path.read_text(encoding="utf-8").splitlines()
    lines[2] = lines[2].replace("101.00", "101.12345")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["coverage"][0]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    history, _, digits, _ = duka.load_archive_history(root, "UKOUSD", "M15", cutoff)
    assert len(history) == 1
    assert digits == 2


def test_live_feed_may_supersede_a_stale_archive_bar_only_when_explicit():
    opened = int(datetime(2026, 12, 9, 12, tzinfo=timezone.utc).timestamp())
    history = [(opened, 100, 102, 99, 101)]
    live = [(opened, 100, 103, 98, 100.5)]
    with pytest.raises(ValueError, match="conflict"):
        duka.merge_history_and_live(history, live, "H4", opened + 4 * 3600)
    merged = duka.merge_history_and_live(
        history, live, "H4", opened + 4 * 3600, prefer_live=True)
    assert merged.opened[0][:5] == live[0]
