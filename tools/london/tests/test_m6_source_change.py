"""Offline M6 integration checks for broker identity and partial coverage."""
from types import SimpleNamespace
from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from motor_smc.instrumentos import resolve_session_mt5_contract

import run_daily
import freshness
from provider_routing import DUKASCOPY, MT5, routes


class Broker:
    def __init__(self, server, symbols):
        self.server = server
        self._symbols = {row.name: row for row in symbols}

    def symbol_info(self, name):
        return self._symbols.get(name)

    def symbols_get(self):
        return tuple(self._symbols.values())

    def symbol_select(self, name, selected):
        return name in self._symbols


def contract(name, digits, point, tick=None, description="", base="EUR", quote="USD"):
    return SimpleNamespace(name=name, digits=digits, point=point,
                           trade_tick_size=tick or point, custom=False,
                           expiration_time=0, description=description,
                           currency_base=base, currency_profit=quote)


def test_two_brokers_resolve_distinct_suffix_and_precision_without_price_comparison():
    alpha = Broker("Alpha-Demo", [contract("EURUSD.a", 5, .00001)])
    beta = Broker("Beta-Live", [contract("EURUSDpro", 3, .001),
                                  contract("GBPUSD", 5, .00001, base="GBP")])
    alpha._symbols = {"EURUSD.a": contract("EURUSD.a", 5, .00001)}
    result = resolve_session_mt5_contract(alpha, "EURUSD")
    assert result["status"] == "RESOLVED" and result["broker_symbol"] == "EURUSD.a"
    assert result["digits"] == 5

    beta._symbols = {"EURUSDpro": contract("EURUSDpro", 3, .001)}
    result = resolve_session_mt5_contract(beta, "EURUSD")
    assert result["status"] == "RESOLVED" and result["broker_symbol"] == "EURUSDpro"
    assert result["digits"] == 3 and result["tick_size"] == .001


def test_ambiguous_and_missing_contracts_are_per_symbol_diagnostics():
    broker = Broker("Mixed-Demo", [contract("EURUSD.a", 5, .00001),
                                    contract("EURUSD.pro", 3, .001)])
    result = resolve_session_mt5_contract(broker, "EURUSD")
    assert result["status"] == "UNAVAILABLE"
    assert result["reason"].startswith("AMBIGUOUS_BROKER_SYMBOL")
    missing = resolve_session_mt5_contract(broker, "GBPUSD")
    assert missing["status"] == "UNAVAILABLE" and "MISSING" in missing["reason"]


def test_partial_capture_keeps_fresh_instruments_and_reports_other_reasons():
    symbols = ("EURUSD", "GBPUSD", "UKOUSD")
    allocation = routes(symbols)
    cutoff = 1_800_000_000
    periods = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900}
    def frame_row(frame):
        close = cutoff if frame == "M15" else cutoff - periods[frame] // 2
        return {"freshness_status": "FRESH", "last_bar_open_epoch": close - periods[frame],
                "last_bar_close_epoch": close, "cutoff_epoch": cutoff, "reasons": []}
    evidence = {
        "symbol_resolution.json": {"symbols": {
            "EURUSD": {"status": "RESOLVED"},
            "GBPUSD": {"status": "RESOLVED"},
            "UKOUSD": {"status": "VERIFIED"},
        }},
        "freshness_report.json": {
            "cutoff_epoch": cutoff,
            "broker_clock": {"source": "max_last_tick_time"},
            "results": {
                "EURUSD": {tf: frame_row(tf) for tf in run_daily.exporter.PROFILE},
                "GBPUSD": {**{tf: frame_row(tf) for tf in run_daily.exporter.PROFILE},
                           "H1": {**frame_row("H1"), "last_bar_close_epoch": cutoff - periods["H1"]}},
            },
        },
    }
    eligible, excluded = run_daily.eligible_capture_symbols(symbols, evidence, allocation)
    assert eligible == ("EURUSD", "UKOUSD")
    assert excluded["GBPUSD"].startswith("STALE_OR_INCOMPLETE_FRAMES:H1=")


def test_documented_utc_closed_frames_do_not_require_a_broker_tick_offset():
    symbols = ("EURUSD", "UKOUSD")
    cutoff = 1_800_000_000
    fresh = {tf: {"freshness_status": "FRESH", "last_bar_open_epoch": cutoff - period,
                  "last_bar_close_epoch": cutoff if tf == "M15" else cutoff - period // 2,
                  "cutoff_epoch": cutoff, "reasons": []}
             for tf, period in {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900}.items()}
    evidence = {
        "symbol_resolution.json": {"symbols": {
            "EURUSD": {"status": "RESOLVED"}, "UKOUSD": {"status": "VERIFIED"}}},
        "freshness_report.json": {"cutoff_epoch": cutoff,
                                  "broker_clock": {"source": "unavailable"},
                                  "results": {"EURUSD": fresh}},
    }
    eligible, excluded = run_daily.eligible_capture_symbols(symbols, evidence, routes(symbols))
    assert eligible == ("EURUSD", "UKOUSD")
    assert not excluded


def test_mt5_position_zero_descending_rates_are_normalized_without_warning():
    # copy_rates_from_pos commonly returns position 0 (newest) first.
    bars = [
        {"time": 10800, "open": 3, "high": 4, "low": 2, "close": 3, "tick_volume": 5, "spread": 0, "real_volume": 0},
        {"time": 7200, "open": 2, "high": 3, "low": 1, "close": 2, "tick_volume": 5, "spread": 0, "real_volume": 0},
        {"time": 3600, "open": 1, "high": 2, "low": 0, "close": 1, "tick_volume": 5, "spread": 0, "real_volume": 0},
    ]
    cell = freshness.classify_series(
        bars, period_seconds=3600, cutoff_epoch=14400,
        interpretation="raw", symbol="EURUSD", timeframe="H1",
    )
    assert cell["last_bar_open_epoch"] == 10800
    assert "NON_MONOTONIC_ROWS_SORTED" not in cell["reasons"]
    assert "DUPLICATE_BAR_TIMES" not in cell["reasons"]


@pytest.mark.parametrize("times,reason", [
    ([3600, 10800, 7200], "NON_MONOTONIC_ROWS_SORTED"),
    ([3600, 7200, 7200], "DUPLICATE_BAR_TIMES"),
])
def test_mixed_or_duplicate_mt5_rates_remain_flagged(times, reason):
    bars = [
        {"time": stamp, "open": float(i), "high": float(i + 1),
         "low": float(i - 1), "close": float(i), "tick_volume": 5,
         "spread": 0, "real_volume": 0}
        for i, stamp in enumerate(times)
    ]
    cell = freshness.classify_series(
        bars, period_seconds=3600, cutoff_epoch=14400,
        interpretation="raw", symbol="EURUSD", timeframe="H1",
    )
    assert reason in cell["reasons"]


def test_missing_or_stale_frame_is_excluded_individually():
    symbols = ("EURUSD", "UKOUSD")
    cutoff = 1_800_000_000
    evidence = {
        "symbol_resolution.json": {"symbols": {
            "EURUSD": {"status": "RESOLVED"}, "UKOUSD": {"status": "VERIFIED"}}},
        "freshness_report.json": {"cutoff_epoch": cutoff,
                                  "broker_clock": {"source": "unavailable"},
                                  "results": {"EURUSD": {tf: {
                                      "freshness_status": "FRESH",
                                      "last_bar_open_epoch": cutoff - period,
                                      "last_bar_close_epoch": cutoff - period // 2,
                                      "cutoff_epoch": cutoff, "reasons": []}
                                      for tf, period in (('D1',86400),('H4',14400),('H1',3600))}}},
    }
    eligible, excluded = run_daily.eligible_capture_symbols(symbols, evidence, routes(symbols))
    assert eligible == ("UKOUSD",)
    assert excluded["EURUSD"].startswith("STALE_OR_INCOMPLETE_FRAMES:M15=CLOSED_BAR_TIMESTAMP_MISSING")


def test_utc_rates_keep_cutoff_when_broker_tick_clock_is_plus_two_hours(monkeypatch):
    from datetime import datetime, timezone

    cutoff = int(datetime(2026, 12, 11, 8, 15, tzinfo=timezone.utc).timestamp())
    periods = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900}
    codes = {"D1": 1, "H4": 2, "H1": 3, "M15": 4}

    class RatesApi:
        TIMEFRAME_D1, TIMEFRAME_H4, TIMEFRAME_H1, TIMEFRAME_M15 = 1, 2, 3, 4

        def symbol_info(self, name):
            return SimpleNamespace(name=name)

        def symbol_info_tick(self, name):
            return SimpleNamespace(time=cutoff + 7200)

        def symbol_select(self, name, selected):
            return name == "EURUSD.fx"

        def copy_rates_from_pos(self, name, timeframe, start, count):
            frame = next(key for key, value in codes.items() if value == timeframe)
            period = periods[frame]
            first = cutoff // period * period - 4 * period
            return [{"time": opened, "open": 1.0, "high": 1.1, "low": .9, "close": 1.0,
                     "tick_volume": 5, "spread": 2, "real_volume": 0}
                    for opened in range(first, first + 5 * period, period)]

    monkeypatch.setattr(freshness._time, "time", lambda: cutoff)
    report = freshness.build_report(
        RatesApi(), cutoff, ("EURUSD",), interpretation="raw", clock_offset_override=0,
        clock_source="ticks", timeframes=tuple(periods), broker_symbols={"EURUSD": "EURUSD.fx"})
    assert report["broker_clock"]["offset_seconds_raw"] == 7200
    assert report["broker_clock"]["override_applied"] is True
    assert report["broker_clock_offset_seconds"] == 0
    assert report["engine_cutoff_epoch"] == cutoff
    assert all(report["results"]["EURUSD"][frame]["freshness_status"] == "FRESH"
               for frame in periods)
    assert report["results"]["EURUSD"]["M15"]["last_bar_close_epoch"] == cutoff
    assert report["results"]["EURUSD"]["M15"]["last_bar_open_epoch"] == cutoff - 900


def test_provider_routing_remains_mandated_for_oil_and_mt5_catalog():
    assert routes(("UKOUSD", "USOUSD"))["UKOUSD"].provider == DUKASCOPY
    assert routes(("UKOUSD", "USOUSD"))["USOUSD"].provider == DUKASCOPY
    assert routes(("EURUSD", "GBPUSD"))["EURUSD"].provider == MT5


def test_dukascopy_external_capture_exports_only_verified_closed_rows():
    cutoff = 1796725800
    merged, proofs, analyses = {}, {}, {}
    for frame, (_, period) in run_daily.duka.FRAMES.items():
        opened = cutoff // period * period - period
        merged[frame] = SimpleNamespace(opened=(
            (opened, 70.0, 72.0, 69.0, 71.0, True),
            (opened + period, 71.0, 75.0, 70.0, 74.0, False),
        ))
        proofs[frame] = {"price_digits": 2, "archive_manifest_sha256": "a" * 64,
                         "live_files": [{"utc_date": "2026-12-08", "sha256": "b" * 64,
                                         "bytes": 12}]}
        analyses[frame] = {"latest_closed": opened + period, "asof": opened + period,
                           "last_closed_by_tf": {frame: opened + period}}
    capture = run_daily._dukascopy_capture_payload(
        SimpleNamespace(REVISION="engine-r1"), "UKOUSD", "Brent", "capture-123",
        cutoff, analyses, proofs, merged)
    artifact = capture["capture"]
    assert artifact["time_basis"] == "UTC_VERIFIED"
    assert artifact["clock_evidence"]["clock_offset_seconds"] == 0
    assert artifact["clock_evidence"]["timestamp_semantics"] == "UTC"
    assert artifact["provider"] == DUKASCOPY and artifact["provider_instrument"] == "Brent"
    assert artifact["session_capture_id"] == "capture-123"
    assert len(artifact["capture_id"]) == 32
    assert artifact["capture_id"] != artifact["session_capture_id"]
    assert all(len(artifact["candles"][tf]) == 1 for tf in run_daily.exporter.PROFILE)
    assert all(row["closed"] <= cutoff for rows in artifact["candles"].values() for row in rows)
    assert artifact["auxiliary_inputs"]["spread_available"] is False
    results, checked = run_daily.exporter.validate_external_capture(
        "UKOUSD", DUKASCOPY, {"provider_instrument": "Brent"}, capture, cutoff)
    assert set(results) == set(run_daily.exporter.PROFILE)
    assert checked["capture_id"] == artifact["capture_id"]
