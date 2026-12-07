#!/usr/bin/env python3
"""Offline, no-ATR NY opening-range study for EUR/CAD (research only).

Reads real historical MT5 M15/M5 candles, freezes the NY box from the first
M15 at 08:00 America/New_York, labels A before any result inspection, and
writes a CSV plus an aggregate report. No orders, no alerts, no deployment,
no config changes and no pushes.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import MetaTrader5 as mt5  # noqa: E402
from sesiones import mt5_offset  # noqa: E402
from ny_box_backtest_core import (BAR15, BAR5, approach_body_ratios,
                                  box_from_m15, decision_b,
                                  first_touch_from_below, forward_hour_from_a,
                                  label_window, ny_open_utc,
                                  overshoot_and_setback, wilson)  # noqa: E402

NY = ZoneInfo("America/New_York")


def broker_offset():
    tick = mt5.symbol_info_tick("EURUSD")
    if tick is None:
        return None
    return mt5_offset(int(tick.time), datetime.now(timezone.utc))


def load_bars(symbol, start, end, offset, now):
    out = {}
    for tf, seconds in ((mt5.TIMEFRAME_M15, BAR15), (mt5.TIMEFRAME_M5, BAR5)):
        begin = datetime.combine(start, time(0)) + timedelta(seconds=offset)
        finish = datetime.combine(end + timedelta(days=1), time(0)) + timedelta(seconds=offset)
        rows = mt5.copy_rates_range(symbol, tf, begin, finish)
        if rows is None:
            raise RuntimeError(f"sin historial {symbol} tf={tf}")
        bars = []
        for row in rows:
            real = int(row["time"]) - offset
            if real + seconds > int(now.timestamp()):   # never an open candle
                continue
            bars.append({"time": real, "open": float(row["open"]),
                         "high": float(row["high"]), "low": float(row["low"]),
                         "close": float(row["close"])})
        bars.sort(key=lambda row: row["time"])
        gaps = [(a["time"], b["time"]) for a, b in zip(bars, bars[1:])
                if b["time"] - a["time"] != seconds]
        out[seconds] = (bars, gaps)
    return out


def eligible_days(start, end):
    days = []
    current = start
    while current <= end:
        if current.weekday() < 5:
            before = current - timedelta(days=1)
            after = current + timedelta(days=1)
            dst_change = (datetime.combine(current, time(12), NY).utcoffset()
                          != datetime.combine(before, time(12), NY).utcoffset()
                          or datetime.combine(current, time(12), NY).utcoffset()
                          != datetime.combine(after, time(12), NY).utcoffset())
            if not dst_change:
                days.append(current)
        current += timedelta(days=1)
    return days


def analyse_day(day, bars15, bars5, offset, prior_rejections):
    opened = ny_open_utc(day)
    box = box_from_m15(bars15, opened, offset)
    if box is None:
        return None, {"date": str(day), "reason": "MISSING_OPEN_CANDLE"}
    touch = first_touch_from_below(bars15, box)
    if touch is None:
        return None, {"date": str(day), "reason": "NO_FIRST_TOUCH"}
    following = [bar for bar in bars15 if box["close"] <= bar["time"] < box["session_end"]
                 and bar["time"] > touch["time"]][:4]
    closes = [bar["close"] for bar in following]
    label, complete = label_window(closes, box["high"], box["mid"])
    if not complete:
        following = []
    overshoot, setback = overshoot_and_setback(touch, box)
    ratios = approach_body_ratios(bars15, touch["time"])
    prior = [bar for bar in bars5 if bar["time"] < touch["time"]][-6:]
    swing_low = min((bar["low"] for bar in prior), default=None)
    b = decision_b(bars5, touch["time"], swing_low, box["high"]) if swing_low else {
        "occurred": False, "time": None, "reclaimed_high": None,
        "forward_complete": False, "forward_hours": 1.0}
    forward = forward_hour_from_a(bars5, touch["time"], box["high"])
    row = {
        "date": str(day), "symbol": "EURCAD", "box_open_utc": opened,
        "box_high": box["high"], "box_low": box["low"],
        "touch_time_utc": touch["time"], "label_a": label,
        "window_complete": complete, "overshoot": overshoot, "setback": setback,
        "approach_ratios": ";".join(str(value) for value in ratios),
        "prior_rejections": prior_rejections.get(str(day), 0),
        "level_age_days": (day - date(2024, 1, 1)).days,
        "decision_b": b["occurred"], "b_time_utc": b["time"],
        "b_forward_complete": b["forward_complete"],
        "b_reclaimed_high": b["reclaimed_high"],
        "forward_hour_complete": forward["complete"],
        "forward_hour_reclaimed": forward["reclaimed_high"],
        "session_end_utc": box["session_end"],
    }
    return row, None


def wilson_row(rows, key, predicate=lambda row: True):
    subset = [row for row in rows if predicate(row)]
    hits = sum(1 for row in subset if key(row))
    low, high = wilson(hits, len(subset))
    return {"n": len(subset), "hits": hits,
            "p": (hits / len(subset)) if subset else None,
            "ci95": [low, high]}


def aggregate(rows):
    eligible = [row for row in rows if row["window_complete"]]
    no_break = lambda row: row["label_a"] in ("REJECTION", "LATERAL")
    rejection = lambda row: row["label_a"] == "REJECTION"
    resolved_b = [row for row in rows if row["decision_b"]
                  and row["b_forward_complete"] and row["label_a"] != "BREAK"]
    unconditional = [row for row in rows if row["forward_hour_complete"]
                     and row["label_a"] != "BREAK"]
    return {
        "eligible_windows": len(eligible),
        "p_no_confirmed_break": wilson_row(eligible, no_break),
        "p_rejection": wilson_row(eligible, rejection),
        "p_reclaim_given_b": wilson_row(resolved_b, lambda r: r["b_reclaimed_high"] is True),
        "p_reclaim_unconditional_same_hour": wilson_row(
            unconditional, lambda r: r["forward_hour_reclaimed"] is True),
        "labels": dict(Counter(row["label_a"] for row in rows)),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Offline NY opening-range study for EUR/CAD; research only.")
    parser.add_argument("--start", default="2024-01-02")
    parser.add_argument("--end", default="2026-11-20")
    parser.add_argument("--split", default="2025-10-01")
    parser.add_argument("--symbol", default="EURCAD")
    parser.add_argument("--out", default=str(ROOT / "reports" / "ny_box_backtest"))
    parser.add_argument("--nov24", action="store_true", help="time-alignment replay only")
    args = parser.parse_args(argv)

    start, end, split = (date.fromisoformat(value) for value in
                         (args.start, args.end, args.split))
    replay_day = date(2026, 11, 24)
    if args.nov24 and end < replay_day:
        end = replay_day
    now = datetime.now(timezone.utc)
    if not mt5.initialize():
        raise SystemExit(f"MT5_NO_ACCESS: {mt5.last_error()}")
    try:
        offset = broker_offset()
        if offset is None:
            raise SystemExit("BROKER_CLOCK_UNVERIFIED: no fresh EURUSD tick")
        data = load_bars(args.symbol, start, end, offset, now)
    finally:
        mt5.shutdown()
    bars15, gaps15 = data[BAR15]
    bars5, gaps5 = data[BAR5]
    if not bars15 or not bars5:
        raise SystemExit("DATA_UNAVAILABLE")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    days = eligible_days(start, end)
    prior_rejections = {}
    rows, exclusions = [], []
    for day in days:
        row, excluded = analyse_day(day, bars15, bars5, offset, prior_rejections)
        if excluded:
            exclusions.append(excluded)
            continue
        if row["label_a"] == "REJECTION":
            prior_rejections[str(day + timedelta(days=1))] = \
                prior_rejections.get(str(day + timedelta(days=1)), 0) + 1
        rows.append(row)

    dev = [row for row in rows if row["date"] < str(split)]
    holdout = [row for row in rows if row["date"] >= str(split)]
    fields = list(rows[0].keys()) if rows else []
    with (out / "eurcad_first_touch.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    report = {
        "schema_version": "ny-box-backtest/1.0",
        "mode": "OBSERVE_ONLY_NO_ORDER", "entry_authorized": False,
        "symbol": args.symbol, "source": "MetaTrader5 local history (FundedNext-Server 3)",
        "broker_clock_offset_seconds": offset,
        "dates": {"start": str(start), "end": str(end), "split": str(split)},
        "candle_counts": {"M15": len(bars15), "M5": len(bars5)},
        "gaps": {"M15": len(gaps15), "M5": len(gaps5),
                 "samples": {"M15": gaps15[:10], "M5": gaps5[:10]}},
        "eligible_sessions": len(days), "first_touch_rows": len(rows),
        "excluded_sessions": len(exclusions), "exclusions": exclusions,
        "dev": aggregate(dev), "holdout": aggregate(holdout),
        "note": "Labels frozen before aggregation; no ATR, no trade or TP inference.",
    }
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    if args.nov24:
        opened = ny_open_utc(replay_day)
        box = box_from_m15(bars15, opened, offset)
        touch = first_touch_from_below(bars15, box) if box else None
        replay = {
            "date": str(replay_day), "symbol": "EURCAD",
            "purpose": "TIME_ALIGNMENT_ONLY_NOT_PROOF",
            "ny_local_open": "08:00 America/New_York",
            "et_utc_offset_hours": datetime.combine(
                replay_day, time(12), NY).utcoffset().total_seconds() / 3600,
            "open_real_utc": opened,
            "open_broker_encoded": opened + offset,
            "box": box, "first_touch_utc": touch["time"] if touch else None,
            "aligned": bool(box and datetime.fromtimestamp(
                opened, timezone.utc).strftime("%H:%M") == "13:00"
                and box["open"] == opened
                and box["close"] == opened + BAR15
                and box["session_end"] == ((opened + offset) // 86400 + 1) * 86400 - offset),
        }
        (out / "nov24_replay.json").write_text(
            json.dumps(replay, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n")
    print("ROWS", len(rows), "DEV", len(dev), "HOLDOUT", len(holdout),
          "EXCLUDED", len(exclusions))
    print("DEV", json.dumps(report["dev"]["p_no_confirmed_break"]),
          "HOLDOUT", json.dumps(report["holdout"]["p_no_confirmed_break"]))
    print("OUT", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
