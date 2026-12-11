"""Universo confirmado y nombres del terminal FundedNext."""

import json
from pathlib import Path
import re


def read_instrument_catalog():
    # This resource is also served by older SMC servers that lack /api/poi-universe.
    page = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")
    match = re.search(r'<script id="mt5Catalog" type="application/json">\s*(.*?)\s*</script>', page, re.S)
    if match is None:
        raise RuntimeError("Falta el catálogo confirmado de MT5 en index.html.")
    return json.loads(match[1])


CATALOG = read_instrument_catalog()
FOREX_SYMBOLS = tuple(CATALOG["forex"])
INDEX_SYMBOLS = CATALOG["indices"]
COMMODITY_SYMBOLS = CATALOG["commodities"]
SYMBOL_GROUPS = {"forex": FOREX_SYMBOLS, "indices": tuple(INDEX_SYMBOLS.values()),
                 "commodities": tuple(COMMODITY_SYMBOLS.values())}
MT5_SYMBOLS = FOREX_SYMBOLS + SYMBOL_GROUPS["indices"] + SYMBOL_GROUPS["commodities"]
ALERT_SYMBOLS = ("EURUSD", "GBPJPY", "US30")
WATCH_SYMBOLS = (*FOREX_SYMBOLS, "US30")

MT5_SYMBOL_ALIASES = {
    "GER30": ("DE40", "Germany 40 Index"),
    "NDX100": ("USTEC", "US Tech 100 Index"),
    "SPX500": ("US500", "US SPX 500 Index"),
}


class MT5SymbolResolutionError(RuntimeError):
    """The broker exposes multiple possible symbols for one public name."""


def resolve_mt5_symbol(mt5, symbol):
    """Resolve a canonical public symbol without guessing broker names.

    Exact catalog symbols are accepted only by exact name.  The three verified
    index aliases require the broker symbol name, description and non-expiring
    non-custom instrument metadata to match.
    """
    if symbol not in MT5_SYMBOLS:
        return None

    candidates = []
    exact = mt5.symbol_info(symbol)
    if exact is not None:
        candidates.append(symbol)

    alias = MT5_SYMBOL_ALIASES.get(symbol)
    if alias is not None:
        broker_symbol, expected_description = alias
        info = mt5.symbol_info(broker_symbol)
        if (info is not None
                and getattr(info, "description", None) == expected_description
                and getattr(info, "custom", None) is False
                and int(getattr(info, "expiration_time", 0) or 0) == 0):
            candidates.append(broker_symbol)

    candidates = list(dict.fromkeys(candidates))
    if len(candidates) > 1:
        raise MT5SymbolResolutionError(
            f"Ambiguous MT5 symbols for canonical symbol {symbol}: {candidates}")
    return candidates[0] if candidates else None
