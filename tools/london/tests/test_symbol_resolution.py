import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from motor_smc.instrumentos import (MT5SymbolResolutionError, MT5_SYMBOL_ALIASES,
                                   resolve_mt5_symbol)
from tools.london import freshness


class SymbolInfo:
    def __init__(self, description=None, custom=False, expiration_time=0):
        self.description = description
        self.custom = custom
        self.expiration_time = expiration_time


class FakeMT5:
    TIMEFRAME_D1 = "D1"
    TIMEFRAME_H4 = "H4"
    TIMEFRAME_H1 = "H1"
    TIMEFRAME_M15 = "M15"

    def __init__(self, symbols):
        self.symbols = symbols
        self.copied = []

    def symbol_info(self, symbol):
        return self.symbols.get(symbol)

    def symbol_select(self, symbol, selected):
        return True

    def copy_rates_from_pos(self, symbol, timeframe, position, count):
        self.copied.append((symbol, timeframe))
        return []


@pytest.mark.parametrize("canonical", list(MT5_SYMBOL_ALIASES))
def test_resolver_accepts_only_verified_index_alias(canonical):
    broker_symbol, description = MT5_SYMBOL_ALIASES[canonical]
    mt5 = FakeMT5({broker_symbol: SymbolInfo(description)})
    assert resolve_mt5_symbol(mt5, canonical) == broker_symbol


@pytest.mark.parametrize("change", [
    {"description": "wrong"},
    {"custom": True},
    {"expiration_time": 1799999999},
])
def test_resolver_rejects_unverified_alias(change):
    broker_symbol, description = MT5_SYMBOL_ALIASES["GER30"]
    info = SymbolInfo(description)
    for key, value in change.items():
        setattr(info, key, value)
    assert resolve_mt5_symbol(FakeMT5({broker_symbol: info}), "GER30") is None


def test_resolver_rejects_ambiguous_exact_and_alias():
    mt5 = FakeMT5({
        "GER30": SymbolInfo("Legacy exact symbol"),
        "DE40": SymbolInfo("Germany 40 Index"),
    })
    with pytest.raises(MT5SymbolResolutionError, match="Ambiguous"):
        resolve_mt5_symbol(mt5, "GER30")


def test_resolver_fails_closed_for_missing_or_unknown_symbol():
    mt5 = FakeMT5({})
    assert resolve_mt5_symbol(mt5, "EURUSD") is None
    assert resolve_mt5_symbol(mt5, "UNKNOWN") is None


def test_freshness_preserves_canonical_symbol_while_reading_alias():
    mt5 = FakeMT5({"DE40": SymbolInfo("Germany 40 Index")})
    report = freshness.build_report(
        mt5, 1795767300, ["GER30"], clock_source="disabled")
    assert list(report["results"]) == ["GER30"]
    assert all(cell["symbol"] == "GER30"
               for cell in report["results"]["GER30"].values())
    assert [symbol for symbol, _ in mt5.copied] == ["DE40"] * 4


def test_freshness_records_invalid_alias_as_symbol_missing():
    mt5 = FakeMT5({"DE40": SymbolInfo("wrong description")})
    report = freshness.build_report(
        mt5, 1795767300, ["GER30"], clock_source="disabled")
    assert mt5.copied == []
    assert {cell["freshness_status"]
            for cell in report["results"]["GER30"].values()} == {"SYMBOL_MISSING"}
