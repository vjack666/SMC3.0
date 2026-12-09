import csv
from datetime import date, datetime, timezone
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


def test_fetch_day_applies_exact_session_cutoff_before_returning_bars():
    day = date(2026, 12, 9)
    cutoff = int(datetime(2026, 12, 9, 8, 30, tzinfo=timezone.utc).timestamp())

    def simulated(args, **kwargs):
        out = Path(args[args.index("-dir") + 1])
        csv_file(out, [row(cutoff - 900), row(cutoff), row(cutoff + 900)])
        return type("Proc", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    bars = duka.fetch_day("UKOUSD", "M15", day, cutoff=cutoff,
                          runner=simulated, npx="fake")
    assert [item[0] for item in bars.closed] == [cutoff - 900]
    assert [item[0] for item in bars.opened] == [cutoff - 900, cutoff]
    with pytest.raises(ValueError, match="inside the requested UTC date"):
        duka.fetch_day("UKOUSD", "M15", day, cutoff=cutoff + 86400,
                       runner=simulated, npx="fake")


def test_empty_headerless_daily_response_is_opt_in(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("", encoding="utf-8")
    cutoff = int(datetime(2026, 12, 9, 8, 15, tzinfo=timezone.utc).timestamp())
    with pytest.raises(ValueError, match="schema"):
        duka.parse_raw(path, "D1", cutoff)
    assert duka.parse_raw(path, "D1", cutoff, allow_empty=True) == duka.SessionBars("D1", (), ())
