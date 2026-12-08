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

# Account-scoped index names observed in the verified DEMO catalog. These are
# explicit contracts, never fuzzy aliases. Oil symbols intentionally have no
# fallback until the active account exposes a matching contract.
SESSION_INDEX_ALIASES = {
    "GER30": ("DE40", "Germany 40 Index"),
    "NDX100": ("USTEC", "US Tech 100 Index"),
    "SPX500": ("US500", "US SPX 500 Index"),
}


def resolve_session_mt5_symbol(api, symbol):
    """Resolve one canonical ICT3 label against this connected MT5 catalog."""
    info = api.symbol_info(symbol)
    if info is not None and getattr(info, "name", None) == symbol:
        return symbol
    alias = SESSION_INDEX_ALIASES.get(symbol)
    if alias is None:
        return None
    candidate, description = alias
    info = api.symbol_info(candidate)
    if (info is not None and getattr(info, "name", None) == candidate
            and getattr(info, "custom", False) is False
            and not getattr(info, "expiration_time", 0)
            and str(getattr(info, "description", "")).casefold() == description.casefold()):
        return candidate
    return None
