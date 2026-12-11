"""MT5 feed uses the configured source's own uniquely identified symbols."""
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

import motor_smc.mt5_feed as feed


class SimulatedBroker:
    TIMEFRAME_D1, TIMEFRAME_H4, TIMEFRAME_H1, TIMEFRAME_M15 = (
        feed.FRAMES["D1"], feed.FRAMES["H4"], feed.FRAMES["H1"], feed.FRAMES["M15"])

    def __init__(self, server, rows):
        self.server = server
        self.rows = {row.name: row for row in rows}
        self.selected = []
        self.rate_reads = []

    def symbols_get(self):
        return tuple(self.rows.values())

    def symbol_info(self, name):
        return self.rows.get(name)

    def symbol_select(self, name, visible):
        self.selected.append((name, visible))
        return name in self.rows

    def symbol_info_tick(self, name):
        return SimpleNamespace(time=1_796_725_800) if name in self.rows else None

    def copy_rates_from_pos(self, name, timeframe, start, count):
        self.rate_reads.append((name, timeframe))
        frame_by_code = {value: frame for frame, value in feed.FRAMES.items()}
        period = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900}[frame_by_code[timeframe]]
        opened = 1_796_725_800 // period * period - period
        factor = 1.0 if self.server == "Alpha" else 100.0
        return [
            {"time": opened - period, "open": factor, "high": factor + 2,
             "low": factor - 1, "close": factor + 1},
            {"time": opened, "open": factor + 1, "high": factor + 3,
             "low": factor, "close": factor + 2},
        ]


def instrument(name, digits, point, base, quote):
    return SimpleNamespace(name=name, digits=digits, point=point, trade_tick_size=point,
                           custom=False, expiration_time=0, description="", 
                           currency_base=base, currency_profit=quote)


@contextmanager
def no_connection(_settings):
    yield


def test_real_feed_entry_points_follow_each_broker_contract(monkeypatch):
    alpha = SimulatedBroker("Alpha", [instrument("GBPUSD.a", 5, .00001, "GBP", "USD"),
                                        instrument("EURUSD.a", 5, .00001, "EUR", "USD")])
    beta = SimulatedBroker("Beta", [instrument("GBPUSDpro", 3, .001, "GBP", "USD"),
                                      instrument("EURUSDpro", 3, .001, "EUR", "USD")])
    monkeypatch.setattr(feed, "connection", no_connection)
    for api, expected, digits, close in ((alpha, "GBPUSD.a", 5, 3.0),
                                         (beta, "GBPUSDpro", 3, 102.0)):
        monkeypatch.setattr(feed, "mt5", api)
        result = feed.read_market_head({"server": api.server}, "GBPUSD", "M15")
        bars, tick, clock = result
        assert set(bars) == {"D1", "H4", "H1", "M15"}
        assert all(name == expected for name, _ in api.rate_reads)
        assert (expected, True) in api.selected
        assert bars["M15"][-1][-1] == close
        assert tick == clock == 1_796_725_800
        resolved = feed.resolve_feed_instrument({"server": api.server}, "GBPUSD")
        assert resolved["broker_symbol"] == expected and resolved["digits"] == digits


def test_ambiguous_currency_contract_is_excluded_before_rates_are_read(monkeypatch):
    api = SimulatedBroker("Ambiguous", [instrument("GBPUSD.a", 5, .00001, "GBP", "USD"),
                                          instrument("GBPUSDpro", 3, .001, "GBP", "USD")])
    monkeypatch.setattr(feed, "connection", no_connection)
    monkeypatch.setattr(feed, "mt5", api)
    with pytest.raises(RuntimeError, match="AMBIGUOUS_BROKER_SYMBOL"):
        feed.read_market_head({"server": api.server}, "GBPUSD", "M15")
    assert api.rate_reads == []
