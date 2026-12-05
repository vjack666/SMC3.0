"""Read-only lifecycle/context for canonical FVG chart marks (closed bars only)."""
from collections import Counter
import math

SCHEMA_VERSION = "1.0"
MODE = "OBSERVE_ONLY_NO_ORDER"
LIMIT = 8
LIVE_STATES = frozenset({"UNTOUCHED", "TOUCHED", "PARTIALLY_MITIGATED"})


def zone_evidence(mark, confirmed_index, bars, interval, digits):
    """Keep canonical bounds. Measure return/depth and adverse closes independently.

    Inputs are ordered, already-truncated closed candles in the mark's own TF.
    A bar gapping past the entire zone cannot prove an intrabar return or fill.
    """
    low, high = (round(mark[key], digits) for key in ("low", "high"))
    if high <= low:
        return None
    bullish = mark["direction"] > 0
    near, far = (high, low) if bullish else (low, high)
    direction = 1 if bullish else -1
    first_touch = last_touch = fill = beyond = reaction = gap = None
    reaction_touch = observed_return = None
    depth = 0.0
    prior_outside = prior_near_side = True
    for bar in bars[confirmed_index + 1:]:
        ts, lo, hi, close = bar.closed, round(bar.low, digits), round(bar.high, digits), round(bar.close, digits)
        hit = lo <= high and hi >= low
        far_wick = lo if bullish else hi
        closed_through = direction * (close - far) < 0
        toward_impulse = direction * (close - near) > 0
        if not hit and prior_near_side and closed_through and not (fill or beyond):
            gap = ts
        if hit:
            first_touch = ts if first_touch is None else first_touch
            last_touch = ts
            depth = max(depth, min(high - low, direction * (near - far_wick)))
            if fill is None and direction * (far_wick - far) <= 0:
                fill = ts
            if (prior_outside and prior_near_side and not (fill or beyond or closed_through)
                    and reaction_touch is None and reaction is None):
                reaction_touch = ts
        if beyond is None and closed_through:
            beyond = ts
        if fill is not None or beyond is not None:
            reaction_touch = None
        elif reaction_touch is not None and ts > reaction_touch and toward_impulse:
            reaction = ts
            observed_return = reaction_touch
            reaction_touch = None
        prior_outside = not hit
        prior_near_side = toward_impulse

    contiguous = all(bars[index].opened == bars[index - 1].opened + interval
                     for index in (confirmed_index - 1, confirmed_index))
    state = ("CLOSED_THROUGH" if beyond is not None else "FULLY_FILLED" if fill is not None
             else "PARTIALLY_MITIGATED" if depth > 0 else "TOUCHED" if first_touch is not None
             else "UNTOUCHED")
    remaining = None
    if state in LIVE_STATES and contiguous:
        endpoint = round(near - direction * depth, digits)
        remaining = {"low": min(far, endpoint), "high": max(far, endpoint)}
    return {
        "state": state, "formed_across_data_gap": not contiguous,
        "first_touch_at": first_touch, "last_touch_at": last_touch,
        "mitigated_fraction": round(depth / (high - low), 6),
        "full_fill_at": fill, "closed_through_at": beyond, "gap_past_at": gap,
        "remaining": remaining,
        # This only proves a closed-bar move away after return. Never promotes
        # a box, guarantees continuation, or certifies an IFVG / actionable retest.
        "reaction": ({"return_at": observed_return, "directional_exit_at": reaction}
                     if reaction is not None else None),
    }


def fvg_marks(marks, frame, interval, digits):
    bars = list(frame.itertuples(index=False))
    by_close = {bar.closed: index for index, bar in enumerate(bars)}
    out = []
    for mark in marks:
        index = by_close.get(mark["confirmed"])
        if mark["kind"] != "FVG" or index is None or index < 2:
            out.append(mark)
            continue
        out.append({**mark, "lifecycle": zone_evidence(mark, index, bars, interval, digits)})
    return out


def context_by_frame(marks, frame, reference, cutoff, digits):
    price, lo, hi = (round(float(reference[key]), digits) for key in ("close", "low", "high"))
    counts = Counter()
    reference_zones, candle_only, near, recent = [], [], [], []
    for mark in marks:
        lifecycle = mark.get("lifecycle")
        if not lifecycle:
            continue
        counts[lifecycle["state"]] += 1
        low, high = (round(mark[key], digits) for key in ("low", "high"))
        inside = low <= price <= high
        # The M15 reference candle cannot visit an older zone until the zone
        # was known by that candle's open. Its close can still end inside it.
        overlap = mark["confirmed"] <= int(reference["opened"]) and lo <= high and hi >= low
        rest = lifecycle["remaining"]
        distance = round(max(rest["low"] - price, price - rest["high"], 0), digits) if rest else None
        row = {key: mark[key] for key in ("id", "tf", "direction", "low", "high", "confirmed")}
        row.update(inside_original=inside, reference_candle_overlaps_original=overlap,
                   inside_remaining=distance == 0 if rest else False, distance_to_remaining=distance,
                   age_mt5_seconds=cutoff - mark["confirmed"], lifecycle=lifecycle)
        if inside:
            reference_zones.append(row)
        elif overlap:
            candle_only.append(row)
        if distance is not None and distance > 0:
            near.append(row)
        if lifecycle["last_touch_at"] is not None:
            recent.append(row)
    newest = lambda row: (-row["confirmed"], row["id"])
    return {
        "bars": len(frame),
        "coverage_from_open": int(frame["opened"].iloc[0]) if len(frame) else None,
        "coverage_through_close": int(frame["closed"].iloc[-1]) if len(frame) else None,
        "state_counts": dict(counts),
        "inside_original_count": len(reference_zones),
        "inside_original": sorted(reference_zones, key=lambda row: (not row["inside_remaining"], *newest(row)))[:LIMIT],
        "candle_only_overlap_count": len(candle_only),
        "candle_only_overlaps": sorted(candle_only, key=newest)[:LIMIT],
        "nearest_remaining": min(near, key=lambda row: (row["distance_to_remaining"], *newest(row))) if near else None,
        "recent_touches": sorted(recent, key=lambda row: (-row["lifecycle"]["last_touch_at"], *newest(row)))[:LIMIT],
    }


def context(frames, marks_by_tf, reference, cutoff, digits):
    return {
        "schema_version": SCHEMA_VERSION, "mode": MODE,
        "clock": "MT5_BROKER_CLOCK",
        "cutoff": cutoff,
        "reference": {"source": "LAST_CLOSED_M15_NOT_LIVE_BID", "open_at": int(reference["opened"]),
                      "closed_at": int(reference["closed"]), "price": float(reference["close"]),
                      "low": float(reference["low"]), "high": float(reference["high"])},
        "lifecycle_scope": "CONFIRMED_NATIVE_TIMEFRAME_CANDLES",
        "all_zones_available_in_their_own_timeframe_marks": True, "list_limit_per_tf": LIMIT,
        "by_tf": {tf: context_by_frame(marks, frames[tf], reference, cutoff, digits)
                  for tf, marks in marks_by_tf.items()},
    }

