"""Lecturas pequeñas para detectar velas cerradas nuevas."""

import MetaTrader5 as mt5

from diario import FRAMES, checked, connection
from ict import PROFILE
from motor_smc.instrumentos import resolve_session_mt5_contract


def resolve_feed_symbol(api, symbol):
    """Resolve and select exactly one usable broker contract for a canonical ICT symbol."""
    result = resolve_session_mt5_contract(api, symbol)
    if result.get("status") != "RESOLVED":
        raise RuntimeError(f"MT5_SYMBOL_UNAVAILABLE:{result.get('reason')}")
    broker_symbol = result["broker_symbol"]
    if not api.symbol_select(broker_symbol, True):
        raise RuntimeError(f"MT5_SYMBOL_SELECT_FAILED:{broker_symbol}: activa el instrumento en Market Watch")
    return result


def resolve_feed_instrument(settings, symbol):
    with connection(settings):
        return resolve_feed_symbol(mt5, symbol)


def read_daily_close(settings, symbol):
    with connection(settings):
        contract = resolve_feed_symbol(mt5, symbol)
        broker_symbol = contract["broker_symbol"]
        rows = checked(mt5.copy_rates_from_pos(broker_symbol, FRAMES["D1"], 0, 2), f"últimas D1 de {symbol}")
        if len(rows) != 2:
            raise RuntimeError(f"MT5 no confirmó la última D1 de {symbol}.")
        return min(int(rows[0]["time"]) + 86400, int(rows[1]["time"]))


def read_market_head(settings, symbol, frame):
    timeframes = tuple(dict.fromkeys((*PROFILE, frame)))
    bars = {}
    with connection(settings):
        contract = resolve_feed_symbol(mt5, symbol)
        broker_symbol = contract["broker_symbol"]
        for tf in timeframes:
            bars[tf] = read_head_bars(broker_symbol, tf)
        tick = mt5.symbol_info_tick(broker_symbol)
        clock_contract = resolve_session_mt5_contract(mt5, "EURUSD") if symbol != "EURUSD" else contract
        clock_symbol = (clock_contract.get("broker_symbol") if clock_contract.get("status") == "RESOLVED"
                        else broker_symbol)
        clock = mt5.symbol_info_tick(clock_symbol)
    return bars, int(tick.time) if tick else None, int(clock.time) if clock else None


def read_head_bars(symbol, frame):
    rates = checked(mt5.copy_rates_from_pos(symbol, FRAMES[frame], 0, 2), f"últimas velas {symbol} {frame}")
    if len(rates) != 2:
        raise RuntimeError(f"MT5 no confirmó la última vela cerrada de {symbol} en {frame}.")
    return tuple((int(row["time"]), *(float(row[k]) for k in ("open", "high", "low", "close")))
                 for row in rates)


def read_watch_heads(settings, symbols):
    observed = {}
    with connection(settings):
        clock_contract = resolve_session_mt5_contract(mt5, "EURUSD")
        clock_symbol = (clock_contract.get("broker_symbol") if clock_contract.get("status") == "RESOLVED"
                        else None)
        clock = mt5.symbol_info_tick(clock_symbol) if clock_symbol else None
        for symbol in symbols:
            try:
                contract = resolve_feed_symbol(mt5, symbol)
                broker_symbol = contract["broker_symbol"]
                bars = read_head_bars(broker_symbol, "M15")
                tick = mt5.symbol_info_tick(broker_symbol)
                observed[symbol] = ({"M15": bars}, int(tick.time) if tick else None,
                                    int(clock.time) if clock else None)
            except (RuntimeError, OSError, ValueError) as exc:
                observed[symbol] = exc
    return observed


def closed_signature(bars):
    """The live candle contributes its opening time only."""
    return tuple((tf, rows[-2], rows[-1][0]) for tf, rows in bars.items())
