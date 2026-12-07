"""Core puro para volumen como contexto, sin MT5 ni escritura.

Ratios relativos dentro del mismo símbolo/temporalidad. Nunca señal direccional,
nunca gate, nunca comparación de volúmenes brutos entre símbolos.
"""
from __future__ import annotations

WINDOW = 20
RISING = 1.05
FALLING = 0.95


def volume_ratio(bars, window=WINDOW):
    """ tick_volume actual / media de las 20 velas cerradas previas. """
    if len(bars) < window + 1:
        return None
    values = [float(bar.get("tick_volume") or 0) for bar in bars]
    prior = values[-window - 1:-1]
    mean = sum(prior) / len(prior) if prior else 0.0
    return values[-1] / mean if mean > 0 else None


def activity_trend(bars, window=WINDOW):
    """Crecen/dicen las barras: media últimas 3 vs 17 anteriores del feed."""
    if len(bars) < window:
        return "N/A"
    values = [float(bar.get("tick_volume") or 0) for bar in bars[-window:]]
    baseline = sum(values[:-3]) / len(values[:-3])
    recent = sum(values[-3:]) / 3
    if baseline <= 0:
        return "N/A"
    ratio = recent / baseline
    if ratio > RISING:
        return "RISING"
    if ratio < FALLING:
        return "FALLING"
    return "FLAT"


def body_range(bar):
    body = abs(float(bar["close"]) - float(bar["open"]))
    rng = float(bar["high"]) - float(bar["low"])
    return body, rng, (body / rng if rng > 0 else None)


def reaction_at_level(bar, prior_bars, window=WINDOW):
    """Nivel conocible: máximo/mínimo de las 20 velas cerradas previas."""
    if len(prior_bars) < window:
        return "N/A"
    sample = prior_bars[-window:]
    high = max(float(row["high"]) for row in sample)
    low = min(float(row["low"]) for row in sample)
    close = float(bar["close"])
    if close > high:
        return "ABOVE_PRIOR_RANGE"
    if close < low:
        return "BELOW_PRIOR_RANGE"
    return "INSIDE_PRIOR_RANGE"


def classify_context(bar, ratio, trend, reaction):
    """Etiqueta de contexto; jamás autoriza entrada ni veto."""
    green = float(bar["close"]) > float(bar["open"])
    if ratio is None or trend == "N/A" or reaction == "N/A":
        return {"label": "N/A", "entry_authorized": False, "veto": False}
    label = "NEUTRAL_CONTEXT"
    if green and trend == "FALLING" and ratio > 1.0:
        label = "PRICE_UP_DECLINING_TICK_ACTIVITY"
    elif not green and trend == "FALLING" and ratio > 1.0:
        label = "PRICE_DOWN_DECLINING_TICK_ACTIVITY"
    elif green and trend == "RISING" and ratio > 1.0:
        label = "PRICE_UP_RISING_TICK_ACTIVITY"
    elif not green and trend == "RISING" and ratio > 1.0:
        label = "PRICE_DOWN_RISING_TICK_ACTIVITY"
    return {"label": label, "entry_authorized": False, "veto": False,
            "reaction": reaction}
