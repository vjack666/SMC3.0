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
    """Resolve a uniquely recognizable canonical name in the connected catalog.

    Exact broker names and explicit index aliases win. A single suffix variant
    is accepted only when the provider exposes it in its symbol catalog. Ambiguous
    matches are excluded; prices, digits and session ranges are never compared
    with another broker.
    """
    contract = resolve_session_mt5_contract(api, symbol)
    return contract["broker_symbol"] if contract["status"] == "RESOLVED" else None


def resolve_session_mt5_contract(api, symbol):
    """Return actionable per-instrument capability and identity diagnostics."""
    def inspect(name):
        info = api.symbol_info(name)
        if info is None or getattr(info, "name", None) != name:
            return None
        digits = getattr(info, "digits", None)
        point = getattr(info, "point", None)
        tick_size = getattr(info, "trade_tick_size", None) or point
        if (type(digits) is not int or not 0 <= digits <= 12
                or not isinstance(point, (int, float)) or point <= 0
                or not isinstance(tick_size, (int, float)) or tick_size <= 0):
            return {"info": info, "reason": "INVALID_CONTRACT_PRECISION_OR_TICK_SIZE"}
        if getattr(info, "custom", False) or getattr(info, "expiration_time", 0):
            return {"info": info, "reason": "NON_STANDARD_OR_EXPIRED_CONTRACT"}
        return {"info": info, "digits": digits, "tick_size": float(tick_size)}

    info = api.symbol_info(symbol)
    if info is not None and getattr(info, "name", None) == symbol:
        found = inspect(symbol)
        if found.get("reason"):
            return {"status": "UNAVAILABLE", "canonical_symbol": symbol,
                    "broker_symbol": None, "reason": found["reason"]}
        return {"status": "RESOLVED", "canonical_symbol": symbol,
                "broker_symbol": symbol, "digits": found["digits"],
                "tick_size": found["tick_size"], "match": "exact"}
    alias = SESSION_INDEX_ALIASES.get(symbol)
    if alias is not None:
        candidate, description = alias
        found = inspect(candidate)
        if (found and not found.get("reason")
                and str(getattr(found["info"], "description", "")).casefold() == description.casefold()):
            return {"status": "RESOLVED", "canonical_symbol": symbol,
                    "broker_symbol": candidate, "digits": found["digits"],
                    "tick_size": found["tick_size"], "match": "verified_alias"}

    try:
        catalog = api.symbols_get()
    except Exception:
        catalog = None
    pair = (symbol[:3], symbol[3:]) if len(symbol) == 6 and symbol.isalpha() else None
    candidates = sorted({getattr(item, "name", "") for item in catalog or ()
                         if getattr(item, "name", "") and pair
                         and str(getattr(item, "currency_base", "")).upper() == pair[0]
                         and str(getattr(item, "currency_profit", "")).upper() == pair[1]})
    valid, unusable = [], []
    for candidate in candidates:
        found = inspect(candidate)
        if found and found.get("reason"):
            unusable.append((candidate, found["reason"]))
        elif found:
            valid.append((candidate, found))
    if len(valid) == 1:
        candidate, found = valid[0]
        return {"status": "RESOLVED", "canonical_symbol": symbol,
                "broker_symbol": candidate, "digits": found["digits"],
                "tick_size": found["tick_size"], "match": "unique_suffix"}
    reason = ("AMBIGUOUS_BROKER_SYMBOL:" + ",".join(name for name, _ in valid)
              if len(valid) > 1 else unusable[0][1] if unusable
              else "SYMBOL_MISSING_NO_VERIFIED_ALIAS_OR_UNIQUE_SUFFIX")
    return {"status": "UNAVAILABLE", "canonical_symbol": symbol,
            "broker_symbol": None, "reason": reason,
            "candidates": [name for name, _ in valid]}
