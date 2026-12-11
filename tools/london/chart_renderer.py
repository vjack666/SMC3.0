"""Deterministic, dependency-free PNG renderer for qualified OHLC captures."""
from __future__ import annotations

import json
import math
import struct
import zlib
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

WIDTH, HEIGHT = 1200, 700
PROFILE = ("D1", "H4", "H1", "M15")
FRAME_SECONDS = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900}
FONT_3X5 = {
    "A": (2, 5, 7, 5, 5), "B": (6, 5, 6, 5, 6), "C": (3, 4, 4, 4, 3),
    "D": (6, 5, 5, 5, 6), "E": (7, 4, 6, 4, 7), "F": (7, 4, 6, 4, 4),
    "G": (3, 4, 5, 5, 3), "H": (5, 5, 7, 5, 5), "I": (7, 2, 2, 2, 7),
    "J": (1, 1, 1, 5, 2), "K": (5, 5, 6, 5, 5), "L": (4, 4, 4, 4, 7),
    "M": (5, 7, 7, 5, 5), "N": (5, 7, 7, 7, 5), "O": (2, 5, 5, 5, 2),
    "P": (6, 5, 6, 4, 4), "Q": (3, 5, 5, 7, 3), "R": (6, 5, 6, 5, 5),
    "S": (3, 4, 2, 1, 6), "T": (7, 2, 2, 2, 2), "U": (5, 5, 5, 5, 7),
    "V": (5, 5, 5, 5, 2), "W": (5, 5, 7, 7, 5), "X": (5, 5, 2, 5, 5),
    "Y": (5, 5, 2, 2, 2), "Z": (7, 1, 2, 4, 7),
    "0": (7, 5, 5, 5, 7), "1": (2, 6, 2, 2, 7), "2": (6, 1, 7, 4, 7),
    "3": (6, 1, 3, 1, 6), "4": (5, 5, 7, 1, 1), "5": (7, 4, 6, 1, 6),
    "6": (3, 4, 7, 5, 7), "7": (7, 1, 2, 2, 2), "8": (7, 5, 7, 5, 7),
    "9": (7, 5, 7, 1, 6), " ": (0, 0, 0, 0, 0), ":": (0, 2, 0, 2, 0),
    "-": (0, 0, 7, 0, 0), ".": (0, 0, 0, 0, 2), "/": (1, 1, 2, 4, 4),
    "|": (2, 2, 2, 2, 2), "_": (0, 0, 0, 0, 7), "+": (0, 2, 7, 2, 0),
}


def validate_ohlc_capture(candles, cutoff, analyses=None, *, error_prefix="CAPTURE",
                          exact_timeframe=True):
    """Common fail-closed validation for native and external capture frames."""
    def fail(code, tf):
        raise ValueError(f"{error_prefix}_{code}:{tf}")

    if not isinstance(candles, dict) or set(candles) != set(PROFILE):
        raise ValueError(f"{error_prefix}_CANDLE_PROFILE_INVALID")
    quality = {}
    for tf in PROFILE:
        rows = candles[tf]
        if not isinstance(rows, (list, tuple)) or not rows:
            fail("EMPTY_FRAME", tf)
        prior_open, prior_close = None, None
        gap_candidates = []
        for index, bar in enumerate(rows):
            try:
                opened, closed = int(bar["opened"]), int(bar["closed"])
                o, h, low, c = (float(bar[k]) for k in ("open", "high", "low", "close"))
            except (KeyError, TypeError, ValueError, OverflowError):
                fail("BAR_INVALID", tf)
            if any(not math.isfinite(value) for value in (o, h, low, c)):
                fail("OHLC_NONFINITE", tf)
            if closed <= opened or closed > int(cutoff):
                fail("BAR_CAUSAL_INVALID", tf)
            if h < max(o, c) or low > min(o, c) or low > h:
                fail("OHLC_INVALID", tf)
            duration = closed - opened
            if duration > FRAME_SECONDS[tf] or (exact_timeframe and duration != FRAME_SECONDS[tf]):
                fail("BAR_DURATION_INVALID", tf)
            if prior_open is not None:
                if opened <= prior_open:
                    fail("BAR_TIMESTAMP_DUPLICATE_OR_UNORDERED", tf)
                if prior_close > opened:
                    fail("BAR_OVERLAP", tf)
                if opened - prior_open > FRAME_SECONDS[tf]:
                    gap_candidates.append({"index": index, "previous_open": prior_open,
                                           "next_open": opened, "classification": "UNCLASSIFIED"})
            prior_open, prior_close = opened, closed
        if analyses is not None:
            result = analyses[tf]
            final_close = int(rows[-1]["closed"])
            if result.get("latest_closed") is None or int(result["latest_closed"]) != final_close:
                fail("ANALYSIS_CLOSE_MISMATCH", tf)
            last_by_tf = result.get("last_closed_by_tf", {}) or {}
            if tf in last_by_tf and int(last_by_tf[tf]) != final_close:
                fail("ANALYSIS_PROFILE_CLOSE_MISMATCH", tf)
            if result.get("asof") is not None and int(result["asof"]) > int(cutoff):
                fail("ANALYSIS_AFTER_CUTOFF", tf)
        quality[tf] = {"bar_count": len(rows), "last_close": int(rows[-1]["closed"]),
                       "gap_candidates": gap_candidates,
                       "calendar_classification": "PENDING_VERSIONED_PROVIDER_CALENDAR"}
    return quality


def _draw_text(buf, text, x, y, *, scale=3, color=(24, 32, 44)):
    cursor = x
    for char in text.upper():
        glyph = FONT_3X5.get(char, FONT_3X5["_"])
        for row, bits in enumerate(glyph):
            for col in range(3):
                if bits & (1 << (2 - col)):
                    _rect(buf, cursor + col * scale, y + row * scale,
                          cursor + (col + 1) * scale - 1, y + (row + 1) * scale - 1, color)
        cursor += 4 * scale
    return {"text": text, "x": x, "y": y, "width": cursor - x - scale,
            "height": 5 * scale, "font": "3x5-pixel", "scale": scale}


def _chunk(kind, payload):
    body = kind + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xffffffff)


def _png(rgb, metadata):
    scan = b"".join(b"\0" + bytes(rgb[y * WIDTH * 3:(y + 1) * WIDTH * 3]) for y in range(HEIGHT))
    text = b"".join(_chunk(b"tEXt", k.encode("latin-1") + b"\0" + v.encode("latin-1", "replace"))
                     for k, v in sorted(metadata.items()))
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", struct.pack(">2I5B", WIDTH, HEIGHT, 8, 2, 0, 0, 0))
            + text + _chunk(b"IDAT", zlib.compress(scan, 9)) + _chunk(b"IEND", b""))


def _pixel(buf, x, y, color):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        i = (y * WIDTH + x) * 3
        buf[i:i + 3] = bytes(color)


def _line(buf, x1, y1, x2, y2, color):
    dx, dy = abs(x2 - x1), -abs(y2 - y1)
    sx, sy = (1 if x1 < x2 else -1), (1 if y1 < y2 else -1)
    err = dx + dy
    while True:
        _pixel(buf, x1, y1, color)
        if x1 == x2 and y1 == y2:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x1 += sx
        if e2 <= dx:
            err += dx
            y1 += sy


def _rect(buf, x1, y1, x2, y2, color):
    for y in range(max(0, y1), min(HEIGHT, y2 + 1)):
        for x in range(max(0, x1), min(WIDTH, x2 + 1)):
            _pixel(buf, x, y, color)


def render_capture(capture, *, symbol, provider, capture_id, revision,
                   cutoff, policy="OBSERVE_ONLY_NO_ORDER", display_timezone="America/Guayaquil",
                   clock_evidence=None, objects=None):
    """Return deterministic PNG bytes and a coordinate/source render spec per frame.

    Input bars are the actual closed rows from the capture contract. Every
    plotted marker retains its source ID and causal availability time.
    """
    if capture.get("time_basis") == "UTC_VERIFIED" and not (
            isinstance(clock_evidence, dict) and clock_evidence.get("verified") is True):
        raise ValueError("CLOCK_EVIDENCE_REQUIRED_FOR_UTC_CHARTS")
    if set(capture.get("candles", {})) != set(PROFILE):
        raise ValueError("CAPTURE_PROFILE_MUST_BE_D1_H4_H1_M15")
    validate_ohlc_capture(capture["candles"], cutoff, error_prefix="RENDER_CAPTURE",
                          exact_timeframe=True)
    quality = capture.get("quality", {}) or {}
    gaps_by_tf = {tf: list((quality.get(tf, {}) or {}).get("gap_candidates", []) or [])
                  for tf in PROFILE}
    gaps_pending = sum(
        1 for rows in gaps_by_tf.values() for row in rows
        if row.get("classification") in (None, "UNCLASSIFIED", "UNCLASSIFIED_CALENDAR_GAP")
        or not row.get("calendar_version")
    )
    calendar_certified = (
        capture.get("calendar_gap_classification") == "VERIFIED_VERSIONED_PROVIDER_CALENDAR"
        and gaps_pending == 0
    )
    certification_status = "CERTIFICADO" if calendar_certified else "NO CERTIFICADO"
    gap_label = (f"GAPS PENDIENTES {gaps_pending}" if gaps_pending
                 else "GAPS PENDIENTES 0")
    output, specs = {}, {}
    for tf in PROFILE:
        bars = capture["candles"][tf]
        if not bars:
            raise ValueError("EMPTY_OHLC:" + tf)
        if any(int(b["closed"]) > int(cutoff) for b in bars):
            raise ValueError("FUTURE_CANDLE:" + tf)
        lo = min(b["low"] for b in bars)
        hi = max(b["high"] for b in bars)
        span = max(hi - lo, capture.get("tick_size", 1e-5))
        x0, x1, y0, y1 = 64, WIDTH - 24, 102, HEIGHT - 42
        visible = bars[-min(100, len(bars)):]
        slot = max(1, (x1 - x0) // max(1, len(visible)))
        coords = []
        buf = bytearray([255]) * (WIDTH * HEIGHT * 3)
        stamp_utc = datetime.fromtimestamp(int(cutoff), timezone.utc)
        try:
            stamp_local = stamp_utc.astimezone(ZoneInfo(display_timezone))
        except Exception as exc:
            raise ValueError("DISPLAY_TIMEZONE_UNAVAILABLE:" + str(display_timezone)) from exc
        calendar_label = ("CALENDARIO VERIFICADO" if calendar_certified
                          else "CALENDARIO PENDIENTE")
        labels = [
            _draw_text(buf, f"{symbol} | {tf} | {provider}", 24, 8),
            _draw_text(buf, "UTC " + stamp_utc.strftime("%Y-%m-%d %H:%M") + "Z", 24, 27),
            _draw_text(buf, "GYE " + stamp_local.strftime("%Y-%m-%d %H:%M")
                       + " UTC" + stamp_local.strftime("%z"), 24, 46),
            _draw_text(buf, f"{certification_status} | {gap_label} | {calendar_label}", 24, 65),
        ]
        for n in range(6):
            y = y0 + n * (y1 - y0) // 5
            _line(buf, x0, y, x1, y, (232, 236, 240))
        for i, bar in enumerate(visible):
            x = x0 + i * slot + slot // 2
            def yy(price):
                return y1 - int((price - lo) / span * (y1 - y0))
            rising = bar["close"] >= bar["open"]
            color = (24, 139, 95) if rising else (190, 58, 58)
            _line(buf, x, yy(bar["high"]), x, yy(bar["low"]), color)
            body_y1, body_y2 = sorted((yy(bar["open"]), yy(bar["close"])))
            _rect(buf, x - max(1, slot // 3), body_y1, x + max(1, slot // 3), max(body_y1 + 1, body_y2), color)
            coords.append({"open_epoch": int(bar["opened"]), "close_epoch": int(bar["closed"]),
                           "x": x, "y_open": yy(bar["open"]), "y_high": yy(bar["high"]),
                           "y_low": yy(bar["low"]), "y_close": yy(bar["close"]),
                           "open": bar["open"], "high": bar["high"], "low": bar["low"], "close": bar["close"]})
        frame_objects = []
        for obj in (objects or {}).get("zones", []):
            if obj.get("tf") != tf:
                continue
            if obj.get("price_low") is not None and obj.get("price_high") is not None:
                left_i = next((i for i, b in enumerate(visible)
                               if int(b["opened"]) >= int(obj.get("opened") or 0)), 0)
                right_i = next((i for i, b in enumerate(visible)
                                if int(b["opened"]) >= int(obj.get("confirmed") or 0)), len(visible) - 1)
                xa = x0 + left_i * slot + slot // 2
                xb = x0 + right_i * slot + slot // 2
                ya, yb = yy(obj["price_high"]), yy(obj["price_low"])
                zone_color = (92, 128, 190) if obj.get("direction") in (1, "bullish", "BULL") else (181, 116, 129)
                for edge_y in (ya, yb):
                    _line(buf, xa, edge_y, xb, edge_y, zone_color)
                for edge_x in (xa, xb):
                    _line(buf, edge_x, ya, edge_x, yb, zone_color)
            frame_objects.append({"id": obj.get("object_id"), "kind": obj.get("kind"),
                                  "origin_tf": obj.get("tf"), "low": obj.get("price_low"),
                                  "high": obj.get("price_high"), "opened": obj.get("opened"),
                                  "confirmed": obj.get("confirmed")})
        horizontal_lines = []
        for obj in (objects or {}).get("horizontal_lines", []):
            price = obj.get("price")
            if price is None:
                continue
            y = yy(price)
            _line(buf, x0, y, x1, y, (150, 118, 52))
            horizontal_lines.append({"id": obj.get("object_id"), "label": obj.get("label"),
                                     "price": price, "source": obj.get("source")})
        event_markers = []
        marker_sources = ((objects or {}).get("event_markers", [])
                          + (objects or {}).get("structure_markers", []))
        for obj in marker_sources:
            when, price = obj.get("time"), obj.get("price")
            if when is None or price is None:
                continue
            availability = obj.get("availability_at", when)
            if int(availability) > int(cutoff):
                raise ValueError("FUTURE_EVENT_AVAILABILITY:" + str(obj.get("object_id")))
            match = next((i for i, b in enumerate(visible) if int(b["opened"]) <= int(when) <= int(b["closed"])), None)
            if match is None:
                continue
            x, y = x0 + match * slot + slot // 2, yy(price)
            _line(buf, x - 5, y - 5, x + 5, y + 5, (36, 74, 160))
            _line(buf, x - 5, y + 5, x + 5, y - 5, (36, 74, 160))
            event_markers.append({"id": obj.get("object_id"), "time": when,
                                  "availability_at": availability, "price": price,
                                  "event_id": obj.get("event_id"), "label": obj.get("label"),
                                  "from_state": obj.get("from_state"),
                                  "to_state": obj.get("to_state"), "reason": obj.get("reason"),
                                  "origin_tf": obj.get("origin_tf")})
        specs[tf] = {"schema_version": "ict3-render-spec/1.0", "symbol": symbol,
                     "provider": provider, "timeframe": tf, "cutoff": int(cutoff),
                     "capture_id": capture_id, "revision": revision, "policy": policy,
                     "display_timezone": display_timezone, "time_basis": capture["time_basis"],
                     "clock_evidence": clock_evidence, "bar_count": len(bars),
                     "visible_labels": labels,
                     "certification_status": certification_status,
                     "certification_reason": (None if calendar_certified else
                                              "Versioned provider calendar evidence is pending."),
                     "gaps_pending": gaps_pending,
                     "gap_candidates_by_tf": gaps_by_tf,
                     "calendar_gap_classification": capture.get(
                         "calendar_gap_classification", "PENDING_VERSIONED_PROVIDER_CALENDAR"),
                     "price_range": {"low": lo, "high": hi}, "candles": coords,
                     "objects": frame_objects, "horizontal_lines": horizontal_lines,
                     "event_markers": event_markers,
                     "chart_object_warning": "Objects remain linked to engine IDs; unsupported transitions are not inferred."}
        meta = {"Title": f"{symbol} {tf} {provider}", "CaptureId": capture_id,
                "Provider": provider, "Timeframe": tf, "Cutoff": str(cutoff),
                "VisibleTitle": labels[0]["text"], "VisibleUTC": labels[1]["text"],
                "VisibleGuayaquil": labels[2]["text"],
                "VisibleCertification": labels[3]["text"],
                "Revision": revision, "Policy": policy,
                "RenderSpec": json.dumps(specs[tf], sort_keys=True, separators=(",", ":"))}
        output[tf] = _png(buf, meta)
    return output, {"schema_version": "ict3-render-spec/1.0", "capture_id": capture_id,
                    "symbol": symbol, "provider": provider, "revision": revision,
                    "cutoff": int(cutoff), "time_basis": capture["time_basis"],
                    "clock_evidence": clock_evidence,
                    "certification_status": certification_status,
                    "gaps_pending": gaps_pending,
                    "calendar_gap_classification": capture.get(
                        "calendar_gap_classification", "PENDING_VERSIONED_PROVIDER_CALENDAR"),
                    "charts": specs}
