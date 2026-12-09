"""Closed, auditable provider allocation for the 33 ICT3 instruments.

The instrument identifiers remain the names used by the application. MT5
serves the 31 non-oil instruments; Dukascopy is the approved source for Brent
and WTI. This module records routing policy only. It never invents live data
or translates a missing provider into an MT5 alias.
"""
from __future__ import annotations

from dataclasses import dataclass


MT5 = "MetaTrader5"
DUKASCOPY = "Dukascopy"
DUKASCOPY_INSTRUMENTS = {
    "UKOUSD": "Brent",
    "USOUSD": "WTI",
}


@dataclass(frozen=True)
class InstrumentRoute:
    symbol: str
    provider: str
    provider_instrument: str


def routes(catalog_symbols) -> dict[str, InstrumentRoute]:
    """Return one explicit provider route per requested canonical symbol.

    Diagnostic calls may request a subset; canonical completeness is checked
    by the session certifier, not by this allocation helper.
    """
    symbols = tuple(catalog_symbols)
    if len(set(symbols)) != len(symbols):
        raise ValueError("provider allocation does not accept duplicate instruments")
    return {
        symbol: InstrumentRoute(
            symbol=symbol,
            provider=DUKASCOPY if symbol in DUKASCOPY_INSTRUMENTS else MT5,
            provider_instrument=DUKASCOPY_INSTRUMENTS.get(symbol, symbol),
        )
        for symbol in symbols
    }


def provider_symbols(catalog_symbols) -> dict[str, tuple[str, ...]]:
    allocation = routes(catalog_symbols)
    return {
        MT5: tuple(symbol for symbol, route in allocation.items() if route.provider == MT5),
        DUKASCOPY: tuple(symbol for symbol, route in allocation.items() if route.provider == DUKASCOPY),
    }
