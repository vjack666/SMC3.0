"""Universo confirmado y nombres del terminal FundedNext."""

import json
from pathlib import Path
import re

from account_state import STATE_SCOPE


def read_instrument_catalog():
    # This resource is also served by older SMC servers that lack /api/poi-universe.
    page = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")
    match = re.search(r'<script id="mt5Catalog" type="application/json">\s*(.*?)\s*</script>', page, re.S)
    if match is None:
        raise RuntimeError("Falta el catálogo confirmado de MT5 en index.html.")
    return json.loads(match[1])


def symbols_from_catalog(catalog):
    """Flatten the live ICT3-supported catalog, preserving its declared order."""
    if not isinstance(catalog, dict):
        raise ValueError("El catálogo de instrumentos ICT3 no es un objeto.")
    forex = catalog.get("forex")
    indices = catalog.get("indices")
    commodities = catalog.get("commodities")
    if (not isinstance(forex, list) or not isinstance(indices, dict)
            or not isinstance(commodities, dict)):
        raise ValueError("El catálogo ICT3 no contiene grupos forex, indices y commodities válidos.")
    symbols = tuple(forex) + tuple(indices.values()) + tuple(commodities.values())
    if (not symbols or any(not isinstance(symbol, str) or not symbol.strip() for symbol in symbols)
            or len(set(symbols)) != len(symbols)):
        raise ValueError("El catálogo ICT3 contiene símbolos vacíos o duplicados.")
    return symbols


CATALOG = read_instrument_catalog()
FOREX_SYMBOLS = tuple(CATALOG["forex"])
INDEX_SYMBOLS = CATALOG["indices"]
COMMODITY_SYMBOLS = CATALOG["commodities"]
SYMBOL_GROUPS = {"forex": FOREX_SYMBOLS, "indices": tuple(INDEX_SYMBOLS.values()),
                 "commodities": tuple(COMMODITY_SYMBOLS.values())}
MT5_SYMBOLS = FOREX_SYMBOLS + SYMBOL_GROUPS["indices"] + SYMBOL_GROUPS["commodities"]
ALERT_SYMBOLS = ("EURUSD", "GBPJPY", "US30")
WATCH_SYMBOLS = (*FOREX_SYMBOLS, "US30")

INDEX_ALIASES = {
    "GER30": ("DE40", "Germany 40 Index"),
    "NDX100": ("USTEC", "US Tech 100 Index"),
    "SPX500": ("US500", "US SPX 500 Index"),
}

OIL_DESCRIPTIONS = {
    "UKOUSD": ("brent", "crude oil"),
    "USOUSD": ("wti", "crude oil"),
}


def resolve_mt5_symbol(api, settings, symbol):
    """Resolve against the bound terminal inside its verified read connection."""
    if settings.get("state_scope") != STATE_SCOPE:
        return symbol
    exact = api.symbol_info(symbol)
    if exact is not None and not exact.custom:
        return exact.name

    alternative = INDEX_ALIASES.get(symbol)
    if alternative:
        name, description = alternative
        info = api.symbol_info(name)
        if (info is not None and not info.custom and not info.expiration_time
                and info.description.casefold() == description.casefold()):
            return info.name

    if symbol in OIL_DESCRIPTIONS:
        # Search the active broker on every connection. An ETF, stock or
        # expiring future cannot inherit a continuous oil CFD's history.
        rows = api.symbols_get()
        if rows is None:
            raise RuntimeError(f"MT5 no pudo consultar el catálogo para {symbol}.")
        terms = OIL_DESCRIPTIONS[symbol]
        names = {info.name for info in rows
                 if not info.custom and not info.expiration_time
                 and all(term in info.description.casefold() for term in terms)
                 and not any(part in info.path.casefold() for part in
                             ("stock", "etf", "future", "warrant", "nasdaq"))}
        if len(names) == 1:
            return names.pop()
        if len(names) > 1:
            raise RuntimeError(f"Catálogo MT5 ambiguo para {symbol}.")

    if symbol in FOREX_SYMBOLS or symbol == "XAUUSD":
        # Validate broker decorations with the independently reported currency
        # pair. Require a separator so a different contract isn't guessed by
        # truncating its name. Do not enable hidden instruments.
        broker_rows = api.symbols_get(group=f"{symbol}*,*{symbol}")
        if broker_rows is None:
            raise RuntimeError(f"MT5 no pudo consultar el catálogo para {symbol}.")
        base, quote = symbol[:3], symbol[3:]
        code = re.escape(symbol)
        decorated = re.compile(rf"(?:{code}(?:[._#-][\w#.-]+)?|[\w#.-]+[._#-]{code})", re.IGNORECASE)
        names = {info.name for info in broker_rows if not info.custom and not info.expiration_time
                 and (info.currency_base, info.currency_profit) == (base, quote)
                 and decorated.fullmatch(info.name)}
        if len(names) == 1:
            return names.pop()
        if len(names) > 1:
            raise RuntimeError(f"Catálogo MT5 ambiguo para {symbol}.")

    raise RuntimeError(f"{symbol} no tiene un símbolo equivalente verificado en esta cuenta MT5.")
