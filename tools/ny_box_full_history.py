#!/usr/bin/env python3
"""Full-history offline EUR/CAD NY-box simulation with two clock tracks + volume addendum.

Research only: no ATR, no orders, alerts, deployment, monitoring or main push.
Reads existing MT5 terminal history through the existing adapter. Preserves v1/v2.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from bisect import bisect_left, bisect_right
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import MetaTrader5 as mt5  # noqa: E402
from sesiones import mt5_offset  # noqa: E402
from ny_box_backtest_core import (BAR15, BAR5, box_from_m15, label_window,
                                  ny_open_utc, wilson)  # noqa: E402
from ny_box_v2_core import label_after_l, m5_filter_at_l, mt5_close  # noqa: E402
from ny_box_full_core import (clock_offset, effort_result_at, paper_short_r,
                              relative_volume)  # noqa: E402

NY = Path(r"C:\Users\v_jac\AppData\Roaming\MetaQuotes\Terminal"
          r"\D0E8209F77C8CF37AD8BF550E51FF075\bases\FundedNext-Server 3\history\EURCAD")
TICK = 0.00001
BIN = 0.0001


def sha256(path):
    try:
        with open(path, "rb") as handle:
            digest = hashlib.sha256()
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
    except (PermissionError, OSError):
        return "LOCKED_BY_TERMINAL"
    return digest.hexdigest()


def source_manifest():
    rows = []
    for path in sorted(NY.rglob("*")):
        if path.is_file() and path.suffix.lower() in (".hc", ".hcc"):
            rows.append({"path": str(path), "bytes": path.stat().st_size,
                         "sha256": sha256(path)})
    return rows


def load_raw(symbol, start, end, offset, now):
    result = {}
    for tf, period in ((mt5.TIMEFRAME_M15, BAR15), (mt5.TIMEFRAME_M5, BAR5)):
        begin = datetime.combine(start, time()) + timedelta(seconds=offset)
        finish = datetime.combine(end + timedelta(days=1), time()) + timedelta(seconds=offset)
        rows = mt5.copy_rates_range(symbol, tf, begin, finish)
        if rows is None:
            raise RuntimeError(f"sin historial {symbol} tf={tf}")
        bars = [{"time": int(row["time"]), "open": float(row["open"]),
                 "high": float(row["high"]), "low": float(row["low"]),
                 "close": float(row["close"]),
                 "tick_volume": int(row["tick_volume"])}
                for row in rows if int(row["time"]) + period <= int(now.timestamp())]
        bars.sort(key=lambda row: row["time"])
        seen, duplicates = set(), []
        for bar in bars:
            if bar["time"] in seen:
                duplicates.append(bar["time"])
            seen.add(bar["time"])
        gaps = [(a["time"], b["time"]) for a, b in zip(bars, bars[1:])
                if b["time"] - a["time"] != period]
        result[period] = {"bars": bars, "gaps": gaps, "duplicates": duplicates}
    return result


def convert(bars, offset_for_date):
    out = []
    for bar in bars:
        broker_day = datetime.fromtimestamp(bar["time"], timezone.utc).date()
        offset = offset_for_date(broker_day)
        if offset is None:
            continue
        row = dict(bar)
        row["time"] = bar["time"] - offset
        out.append(row)
    return out


def window(bars, times, lo, hi):
    return bars[bisect_left(times, lo):bisect_right(times, hi)]


def eligible_days(start, end):
    current, days = start, []
    while current <= end:
        if current.weekday() < 5:
            days.append(current)
        current += timedelta(days=1)
    return days


def verified_offsets():
    evidence = {}
    base = ROOT / "reports" / "ict3_london" / "snapshots"
    for folder in sorted(base.glob("????-??-??/london_0815")):
        path = folder / "freshness_report.json"
        if path.is_file():
            value = json.loads(path.read_text(encoding="utf-8")).get(
                "broker_clock_offset_seconds")
            if value in (0, 7200, 10800):
                evidence[folder.parent.name] = int(value)
    return evidence


def case_for(day, offset, bars15, bars5):
    opened = ny_open_utc(day)
    box = box_from_m15(bars15, opened, offset)
    if box is None:
        return None, "MISSING_OPEN_CANDLE"
    touch = next((bar for bar in bars15
                  if box["close"] <= bar["time"] < box["session_end"]
                  and float(bar["open"]) < box["high"]
                  and float(bar["high"]) >= box["high"]), None)
    if touch is None:
        return None, "NO_FIRST_TOUCH"
    if float(touch["close"]) >= box["high"]:
        return None, "NOT_A_REJECTION_TOUCH"
    a, l = mt5_close(touch, BAR15), mt5_close(touch, BAR15) + BAR15
    filt = m5_filter_at_l(bars5, a, l, confirm_bars=2)
    label, complete = label_after_l(bars15, l, box["high"], box["mid"])
    a_label, a_complete = label_window(
        [float(row["close"]) for row in sorted(
            (row for row in bars15 if row["time"] > touch["time"]),
            key=lambda r: r["time"])[:4]], box["high"], box["mid"])
    idx = next((i for i, row in enumerate(bars15) if row["time"] == touch["time"]), -1)
    rv = relative_volume([row["tick_volume"] for row in bars15[:idx + 1]], idx) if idx > 0 else None
    prior = [row for row in bars5 if row["time"] <= l][-20:]
    effort = effort_result_at([row["tick_volume"] for row in prior],
                              [row["high"] - row["low"] for row in prior]) if len(prior) >= 3 \
        else {"available": False}
    entry_bar = next((row for row in bars5 if row["time"] >= l), None)
    paper = paper_short_r(
        entry=float(entry_bar["open"]), touch_high=box["high"], tick=TICK,
        bars=[(row["time"], row["high"], row["low"]) for row in bars5
              if l <= row["time"] < l + 3600]) if entry_bar else {"valid": False}
    row = {
        "date": str(day), "offset": offset, "box_high": box["high"],
        "box_low": box["low"], "a_close_utc": a, "l_utc": l,
        "standalone_a_label": a_label, "standalone_a_complete": a_complete,
        "pivot_available": filt["pivot_available"], "filter_fired": filt["fired"],
        "label_after_l": label, "window_complete": complete,
        "relative_volume": rv, "volume_evidence": None if rv is None else rv > 1.0,
        "effort_divergence": effort.get("divergence"),
        "paper_valid": paper["valid"], "paper_r": paper.get("r_multiple"),
        "paper_reason": paper.get("reason"),
    }
    return row, None


def wilson_row(rows, key, pred=lambda row: True):
    subset = [row for row in rows if pred(row)]
    hits = sum(1 for row in subset if key(row))
    low, high = wilson(hits, len(subset))
    return {"n": len(subset), "hits": hits,
            "p": (hits / len(subset)) if subset else None, "ci95": [low, high]}


def summary(rows):
    complete = [row for row in rows if row["window_complete"]]
    counts = Counter(row["label_after_l"] for row in complete)
    n = len(complete)
    def rate(hits):
        low, high = wilson(hits, n)
        return {"n": n, "hits": hits, "p": (hits / n) if n else None,
                "ci95": [low, high]}
    return {"counts": dict(counts),
            "p_no_break": rate(counts["REJECTION"] + counts["LATERAL"]),
            "p_rejection": rate(counts["REJECTION"])}


def lift(with_rows, without_rows):
    a = summary([r for r in with_rows if r["window_complete"]])["p_no_break"]
    b = summary([r for r in without_rows if r["window_complete"]])["p_no_break"]
    if a["p"] is None or b["p"] is None:
        return {"lift": None, "ci95": [None, None], "note": "SAMPLE_TOO_SMALL"}
    se = (a["p"] * (1 - a["p"]) / a["n"] + b["p"] * (1 - b["p"]) / b["n"]) ** 0.5
    diff = a["p"] - b["p"]
    return {"lift": diff, "ci95": [diff - 1.96 * se, diff + 1.96 * se]}


def tick_profile(box_by_date, ticks):
    out = {}
    for day, box in box_by_date.items():
        selected = [row for row in ticks if datetime.fromtimestamp(
            row["time"], timezone.utc).date().isoformat() == day]
        if not selected:
            out[day] = {"status": "N/A", "reason": "NO_TICK_COVERAGE"}
            continue
        mid = [(row["bid"] + row["ask"]) / 2 for row in selected if row["ask"] > 0]
        above = sum(1 for price in mid if price > box["high"])
        inside = sum(1 for price in mid if box["low"] <= price <= box["high"])
        out[day] = {"status": "APPROXIMATE_MID_BINS", "ticks": len(mid),
                    "bin_width": BIN, "above_high": above, "inside_box": inside,
                    "share_above": above / len(mid) if mid else None}
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Full-history NY-box simulation; research only, no ATR.")
    parser.add_argument("--start", default="2024-01-01")
    parser.add_argument("--end", default="2026-11-24")
    parser.add_argument("--out", default=str(ROOT / "reports" / "ny_box_full"))
    args = parser.parse_args(argv)
    start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
    evidence = verified_offsets()
    now = datetime.now(timezone.utc)
    if not mt5.initialize():
        raise SystemExit(f"MT5_NO_ACCESS: {mt5.last_error()}")
    try:
        fresh = mt5.symbol_info_tick("EURUSD")
        if mt5_offset(int(fresh.time), now) != 7200:
            raise SystemExit("BROKER_CLOCK_MISMATCH")
        raw = load_raw("EURCAD", start, end, 7200, now)
        ticks = mt5.copy_ticks_range(
            "EURCAD", datetime(2026, 11, 20), datetime(2026, 11, 26), mt5.COPY_TICKS_ALL)
    finally:
        mt5.shutdown()
    ticks = list(ticks) if ticks is not None else []
    manifest = {"source": str(NY), "files": source_manifest(),
                "commands": ["tools/ny_box_full_history.py",
                             "python -m pytest test_ny_box_full.py -q"]}

    scenarios = {
        "verified": lambda d: evidence.get(str(d)),
        "fixed_plus2": lambda d: 7200,
        "seasonal_plus2_plus3": lambda d: clock_offset("seasonal_plus2_plus3", d),
    }
    results, all_rows = {}, []
    for name, offset_for in scenarios.items():
        m15 = convert(raw[BAR15]["bars"], offset_for)
        m5 = convert(raw[BAR5]["bars"], offset_for)
        times15 = [bar["time"] for bar in m15]
        times5 = [bar["time"] for bar in m5]
        rows, exclusions = [], []
        for day in eligible_days(start, end):
            off = offset_for(day)
            if off is None:
                exclusions.append({"date": str(day), "reason": "UNVERIFIED_BROKER_OFFSET"})
                continue
            opened = ny_open_utc(day)
            lo, hi = opened - 2 * 86400, opened + 2 * 86400
            row, reason = case_for(day, off, window(m15, times15, lo, hi),
                                   window(m5, times5, lo, hi))
            (rows if row else exclusions).append(row if row else {"date": str(day), "reason": reason})
        with_filter = [r for r in rows if r["pivot_available"] and r["filter_fired"]]
        without = [r for r in rows if r["pivot_available"] and not r["filter_fired"]]
        vol_plus = [r for r in with_filter if r["volume_evidence"]]
        rejected = [r for r in rows if r["standalone_a_label"] == "REJECTION"
                    and r["window_complete"]]
        results[name] = {
            "rows": len(rows), "exclusions": exclusions,
            "standalone_a": summary([r for r in rows if r["standalone_a_complete"]]),
            "m5_alone": summary(with_filter), "m5_without": summary(without),
            "m5_lift": lift(with_filter, without),
            "m5_plus_volume": summary(vol_plus),
            "volume_lift": lift(vol_plus, with_filter),
            "volume_coverage": {"relative_volume_available": sum(
                1 for r in rows if r["volume_evidence"] is not None),
                "effort_available": sum(1 for r in rows if r["effort_divergence"] is not None)},
            "paper": {
                "rejection_cohort": len(rejected),
                "valid": sum(1 for r in rejected if r["paper_valid"]),
                "gross_mean_r": (sum(r["paper_r"] for r in rejected
                                     if r["paper_valid"]) / sum(
                    1 for r in rejected if r["paper_valid"]))
                if any(r["paper_valid"] for r in rejected) else None,
                "basis": "CLOSE_OHLC_APPROXIMATION_NO_VERIFIED_COSTS",
            },
        }
        for row in rows:
            all_rows.append({"scenario": name, **row})

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    fields = list(all_rows[0].keys()) if all_rows else []
    with (out / "sessions.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(all_rows)
    profile = tick_profile(
        {row["date"]: {"high": row["box_high"], "low": row["box_low"]}
         for row in all_rows if row["scenario"] == "verified"}, ticks)
    blocks = {}
    for name, value in results.items():
        blocks[name] = dict(Counter(row["date"][:4] for row in all_rows
                                    if row["scenario"] == name))
    report = {
        "schema_version": "ny-box-full/1.0", "mode": "OBSERVE_ONLY_NO_ORDER",
        "entry_authorized": False, "symbol": "EURCAD",
        "v1_status": "INVALID_NOT_REUSED", "v2": "PRESERVED_VERIFIED_TRACK",
        "dates": {"start": str(start), "end": str(end)},
        "bar_counts": {key: len(value["bars"]) for key, value in raw.items()},
        "gap_counts": {key: len(value["gaps"]) for key, value in raw.items()},
        "duplicates": {key: len(value["duplicates"]) for key, value in raw.items()},
        "tick_coverage": {"rows": len(ticks),
                          "range": "2026-11-20..2026-11-25 only; earlier years unavailable"},
        "verified_offset_evidence": evidence,
        "tracks": results, "tick_profile": profile,
        "chronological_blocks": blocks,
        "retrospective": "ALL_DATES_RETROSPECTIVE_NO_UNTOUCHED_CONFIRMATION",
        "volume_rules": {
            "relative": "engine/_volume.py volume_confirm: candle volume / mean prior 20; confirmation only, requires column 'volume'; MT5 tick_volume mapped explicitly",
            "effort": "engine/Wyckoff/effort_result.py: last 3 vs preceding bars, volume ratio>1.5 and range ratio<0.8",
            "profile": "TradingView Volume Profile official concepts: https://www.tradingview.com/support/solutions/43000502040-volume-profile-indicators-basic-concepts/ ; MT5 ticks are broker quote activity, not FX market volume or order flow",
        },
        "limits": "No ATR, no threshold scan, no trade/TP inference; exploratory clock scenarios not selected on performance; paper execution gross close-only approximation.",
    }
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    for name, value in results.items():
        print(name, "rows", value["rows"], "m5lift", value["m5_lift"]["lift"],
              "volplus", value["m5_plus_volume"]["counts"])
    print("OUT", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
