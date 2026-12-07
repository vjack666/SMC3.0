#!/usr/bin/env python3
"""Corrected NY-box v2 study: per-date verified broker clock and fixed L horizon.

Research only. Keeps v1 artifacts untouched; v1's 21.4% vs 71.4% comparison is
marked invalid separately. No orders, alerts, deployment or main push.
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
from ny_box_backtest_core import (BAR15, BAR5, box_from_m15, label_window,
                                  ny_open_utc, wilson)  # noqa: E402
from ny_box_v2_core import (label_after_l, m5_filter_at_l, mt5_close)  # noqa: E402

NY = ZoneInfo("America/New_York")


def verified_offsets(root):
    """Timestamped evidence: offset is accepted ONLY on dates with a snapshot."""
    evidence = {}
    base = root / "reports" / "ict3_london" / "snapshots"
    for folder in sorted(base.glob("????-??-??/london_0815")):
        path = folder / "freshness_report.json"
        if not path.is_file():
            continue
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        value = doc.get("broker_clock_offset_seconds")
        if isinstance(value, int) and value in (0, 7200, 10800):
            evidence[folder.parent.name] = {
                "offset": value, "source": str(path.relative_to(root)).replace("\\", "/")}
    return evidence


def is_dst_transition(day):
    midnight = datetime.combine(day, time(0), NY).utcoffset()
    noon = datetime.combine(day, time(12), NY).utcoffset()
    return midnight != noon


def eligible_days(start, end):
    current, days = start, []
    while current <= end:
        if current.weekday() < 5 and not is_dst_transition(current):
            days.append(current)
        current += timedelta(days=1)
    return days


def load_bars(symbol, begin_date, end_date, query_offset, now):
    result = {}
    for tf, period in ((mt5.TIMEFRAME_M15, BAR15), (mt5.TIMEFRAME_M5, BAR5)):
        begin = datetime.combine(begin_date, time()) + timedelta(seconds=query_offset)
        finish = datetime.combine(end_date + timedelta(days=1), time()) + timedelta(
            seconds=query_offset)
        rows = mt5.copy_rates_range(symbol, tf, begin, finish)
        if rows is None:
            raise RuntimeError(f"sin historial {symbol} tf={tf}")
        bars = [{"time": int(row["time"]), "open": float(row["open"]),
                 "high": float(row["high"]), "low": float(row["low"]),
                 "close": float(row["close"])}
                for row in rows
                if int(row["time"]) + period <= int(now.timestamp())]
        bars.sort(key=lambda row: row["time"])
        gaps = [(a["time"], b["time"]) for a, b in zip(bars, bars[1:])
                if b["time"] - a["time"] != period]
        result[period] = (bars, gaps)
    return result


def analyse(day, offset, bars15, bars5):
    opened = ny_open_utc(day)
    box = box_from_m15(bars15, opened, offset)
    if box is None:
        return None, {"date": str(day), "reason": "MISSING_OPEN_CANDLE"}
    touch = next((bar for bar in bars15
                  if box["close"] <= bar["time"] < box["session_end"]
                  and float(bar["open"]) < box["high"]
                  and float(bar["high"]) >= box["high"]), None)
    if touch is None:
        return None, {"date": str(day), "reason": "NO_FIRST_TOUCH"}
    a = mt5_close(touch, BAR15)                      # A = actual bar close
    if float(touch["close"]) >= box["high"]:
        return None, {"date": str(day), "reason": "NOT_A_REJECTION_TOUCH"}
    l_time = a + BAR15                               # fixed L, never shifts with B
    m5 = m5_filter_at_l(bars5, a_time=a, l_time=l_time, confirm_bars=2)
    label, complete = label_after_l(bars15, l_time, box["high"], box["mid"])
    a_label, a_complete = label_window(
        [float(row["close"]) for row in sorted(
            (row for row in bars15 if row["time"] > touch["time"]), key=lambda r: r["time"])[:4]],
        box["high"], box["mid"])
    row = {
        "date": str(day), "symbol": "EURCAD", "broker_offset_seconds": offset,
        "box_open_utc": opened, "box_high": box["high"], "box_low": box["low"],
        "touch_bar_open_utc": touch["time"], "a_close_utc": a, "l_utc": l_time,
        "touch_close": float(touch["close"]), "standalone_a_label": a_label,
        "standalone_a_complete": a_complete,
        "pivot_available": m5["pivot_available"], "filter_fired": m5["fired"],
        "m5_missing": m5["missing"], "label_after_l": label,
        "window_complete": complete,
    }
    return row, None


def wilson_row(rows, predicate):
    subset = [row for row in rows if predicate(row)]
    hits = sum(1 for row in subset if row["filter_fired"])
    low, high = wilson(hits, len(subset))
    return {"n": len(subset), "hits": hits,
            "p": (hits / len(subset)) if subset else None,
            "ci95": [low, high]}


def outcome_summary(rows):
    complete = [row for row in rows if row["window_complete"]]
    counts = Counter(row["label_after_l"] for row in complete)
    n = len(complete)
    no_break = counts["REJECTION"] + counts["LATERAL"]

    def rate(hits):
        low, high = wilson(hits, n)
        return {"n": n, "hits": hits, "p": (hits / n) if n else None,
                "ci95": [low, high]}

    return {"counts": dict(counts), "p_no_break": rate(no_break),
            "p_rejection": rate(counts["REJECTION"])}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Corrected NY-box v2 study; research only, no ATR.")
    parser.add_argument("--start", default="2024-01-02")
    parser.add_argument("--end", default="2026-11-24")
    parser.add_argument("--retrospective-end", default="2026-11-24")
    parser.add_argument("--out", default=str(ROOT / "reports" / "ny_box_v2"))
    args = parser.parse_args(argv)

    start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
    retro_end = date.fromisoformat(args.retrospective_end)
    evidence = verified_offsets(ROOT)
    if not evidence:
        raise SystemExit("BROKER_OFFSET_EVIDENCE_MISSING")
    query_offset = next(iter(evidence.values()))["offset"]
    now = datetime.now(timezone.utc)
    if not mt5.initialize():
        raise SystemExit(f"MT5_NO_ACCESS: {mt5.last_error()}")
    try:
        fresh = mt5.symbol_info_tick("EURUSD")
        current_offset = mt5_offset(int(fresh.time), now) if fresh else None
        if current_offset != query_offset:
            raise SystemExit("BROKER_CLOCK_MISMATCH")
        data = load_bars("EURCAD", start, end, query_offset, now)
    finally:
        mt5.shutdown()
    bars15, gaps15 = data[BAR15]
    bars5, gaps5 = data[BAR5]

    rows, exclusions = [], []
    for day in eligible_days(start, end):
        entry = evidence.get(str(day))
        if not entry:
            exclusions.append({"date": str(day), "reason": "UNVERIFIED_BROKER_OFFSET"})
            continue
        row, excluded = analyse(day, entry["offset"], bars15, bars5)
        (rows if row else exclusions).append(row if row else excluded)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys()) if rows else []
    with (out / "eurcad_v2.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    retro = [row for row in rows if row["date"] <= str(retro_end)]
    untouched = [row for row in rows if row["date"] > str(retro_end)]
    with_filter = [row for row in retro if row["filter_fired"] and row["pivot_available"]]
    without_filter = [row for row in retro
                      if row["pivot_available"] and not row["filter_fired"]]
    report = {
        "schema_version": "ny-box-v2/1.0", "mode": "OBSERVE_ONLY_NO_ORDER",
        "entry_authorized": False, "symbol": "EURCAD",
        "v1_status": "INVALID_RECOMPARE_21_4_vs_71_4",
        "source": "MetaTrader5 local history (FundedNext-Server 3); bar time = OPEN",
        "broker_offset_evidence": evidence,
        "current_tick_offset": query_offset,
        "dates": {"start": str(start), "end": str(end),
                  "retrospective_end": str(retro_end)},
        "bar_counts": {"M15": len(bars15), "M5": len(bars5)},
        "gap_counts": {"M15": len(gaps15), "M5": len(gaps5)},
        "eligible_sessions": len(eligible_days(start, end)),
        "verifiable_sessions": len(evidence), "rows": len(rows),
        "exclusions": exclusions,
        "standalone_a_baseline": outcome_summary(
            [row for row in retro if row["standalone_a_complete"]]),
        "filter_groups": {
            "rule": "M5 CLOSE in (A,L] below last M5 swing low confirmed before that candle; L=A+900 fixed",
            "with_filter": outcome_summary(
                [row for row in with_filter if row["window_complete"]]),
            "without_filter": outcome_summary(
                [row for row in without_filter if row["window_complete"]]),
            "coverage": {"retained": len(with_filter), "dropped": len(without_filter),
                         "pivot_unavailable": sum(
                             1 for row in retro if not row["pivot_available"])},
            "difference": None if not (with_filter and without_filter) else {
                "p_with": outcome_summary(
                    [r for r in with_filter if r["window_complete"]])["p_no_break"]["p"],
                "p_without": outcome_summary(
                    [r for r in without_filter if r["window_complete"]])["p_no_break"]["p"]},
            "difference_note": None if (with_filter and without_filter)
                else "SAMPLE_TOO_SMALL_DIFFERENCE_UNAVAILABLE",
        },
        "confirmation_sessions": len(untouched),
        "confirmation": "NONE_AVAILABLE_SAMPLE_TOO_SMALL" if not untouched else "AVAILABLE",
        "note": "Retrospective split only; no fresh validation. No ATR, no trade/TP inference.",
    }
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    replay_day = date(2026, 11, 24)
    replay_offset = evidence.get(str(replay_day), {}).get("offset")
    opened = ny_open_utc(replay_day)
    box = box_from_m15(bars15, opened, replay_offset) if replay_offset is not None else None
    replay = {
        "date": str(replay_day), "symbol": "EURCAD",
        "purpose": "TIMING_FIXTURE_ONLY_NOT_EVIDENCE",
        "verified_offset_seconds": replay_offset,
        "open_real_utc": opened,
        "open_broker_encoded": opened + replay_offset if replay_offset is not None else None,
        "box": box,
        "aligned": bool(replay_offset is not None and box
                        and datetime.fromtimestamp(opened, timezone.utc).strftime("%H:%M") == "13:00"
                        and box["open"] == opened and box["close"] == opened + BAR15),
    }
    (out / "nov24_replay.json").write_text(
        json.dumps(replay, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    print("ROWS", len(rows), "EXCLUDED", len(exclusions),
          "WITH", len(with_filter), "WITHOUT", len(without_filter),
          "CONFIRMATION", report["confirmation"])
    print("OUT", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
