"""Lecturas pequeñas para detectar velas cerradas nuevas."""

import MetaTrader5 as mt5

from diario import FRAMES, checked, connection
from ict import PROFILE
from motor_smc.instrumentos import resolve_mt5_symbol


def read_daily_close(settings, symbol):
    with connection(settings):
        broker_symbol = resolve_mt5_symbol(mt5, settings, symbol)
        rows = checked(mt5.copy_rates_from_pos(broker_symbol, FRAMES["D1"], 0, 2), f"últimas D1 de {symbol}")
        if len(rows) != 2:
            raise RuntimeError(f"MT5 no confirmó la última D1 de {symbol}.")
        return min(int(rows[0]["time"]) + 86400, int(rows[1]["time"]))


def read_market_head(settings, symbol, frame):
    timeframes = tuple(dict.fromkeys((*PROFILE, frame)))
    bars = {}
    with connection(settings):
        broker_symbol = resolve_mt5_symbol(mt5, settings, symbol)
        for tf in timeframes:
            bars[tf] = read_head_bars(broker_symbol, tf)
        tick = mt5.symbol_info_tick(broker_symbol)
        clock = read_clock_tick(settings, tick if symbol == "EURUSD" else None)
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
        clock = read_clock_tick(settings)
        for symbol in symbols:
            try:
                broker_symbol = resolve_mt5_symbol(mt5, settings, symbol)
                bars = read_head_bars(broker_symbol, "M15")
                tick = mt5.symbol_info_tick(broker_symbol)
                observed[symbol] = ({"M15": bars}, int(tick.time) if tick else None,
                                    int(clock.time) if clock else None)
            except (RuntimeError, OSError, ValueError) as exc:
                observed[symbol] = exc
    return observed


def read_clock_tick(settings, eurusd_tick=None):
    if eurusd_tick is not None:
        return eurusd_tick
    try:
        return mt5.symbol_info_tick(resolve_mt5_symbol(mt5, settings, "EURUSD"))
    except RuntimeError:
        # An unverified broker clock pauses recovery instead of shifting bars.
        return None


def closed_signature(bars):
    """The live candle contributes its opening time only."""
    return tuple((tf, rows[-2], rows[-1][0]) for tf, rows in bars.items())
