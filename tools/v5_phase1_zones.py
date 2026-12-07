#!/usr/bin/env python3
"""v5 Phase 1: EUR/CAD D1/H4 zone study. Research only, reusable template.

Uses verified ICT2 detectors (pinned engine revision) and the pure causal
core in v5_zone_core.py. No M15 intrabar confirmation, volume, trade rules or deployment.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "ict2"
for entry in (str(ROOT), str(DATA)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import MetaTrader5 as mt5  # noqa: E402
import pandas as pd  # noqa: E402
from detectors.fvg import detect_fvg  # noqa: E402
from detectors.ob import detect_order_blocks  # noqa: E402
from tools.swing import _swing_points, SwingTool  # noqa: E402
from v5_zone_core import (D1, H4, SWING_D1_LOOKBACK, SWING_H4_LOOKBACK,
                          classify_fill, first_visit, knowable_at,
                          reaction_label, window_ok)  # noqa: E402

WINDOW = 3
SPLIT = date(2025, 7, 1)


def load(symbol, tf, start, end, offset):
    begin = datetime.combine(start, time()) + timedelta(seconds=offset)
    finish = datetime.combine(end + timedelta(days=1), time()) + timedelta(seconds=offset)
    rows = mt5.copy_rates_range(symbol, tf, begin, finish)
    if rows is None:
        raise RuntimeError(f"sin historial {symbol} tf={tf}")
    frame = pd.DataFrame({
        "time": [int(row["time"]) for row in rows],
        "open": [float(row["open"]) for row in rows],
        "high": [float(row["high"]) for row in rows],
        "low": [float(row["low"]) for row in rows],
        "close": [float(row["close"]) for row in rows],
    })
    frame = frame.drop_duplicates("time").sort_values("time").reset_index(drop=True)
    return frame


def bars_of(frame):
    return frame.to_dict("records")


def zones_from(frame, tf):
    """Zone records with the exact instant each became knowable."""
    period = D1 if tf == "D1" else H4
    lookback = SWING_D1_LOOKBACK if tf == "D1" else SWING_H4_LOOKBACK
    zones = []
    for index, row in frame.iterrows():
        t = int(row["time"])
        if index > 0:
            prev = frame.iloc[index - 1]
            zones.append({"type": "PRIOR_DAY_HIGH",
                          "direction": -1, "low": float(prev["high"]),
                          "high": float(prev["high"]), "knowable": int(prev["time"]) + period,
                          "tf": tf, "formation": int(prev["time"])})
            zones.append({"type": "PRIOR_DAY_LOW", "direction": 1,
                          "low": float(prev["low"]), "high": float(prev["low"]),
                          "knowable": int(prev["time"]) + period,
                          "tf": tf, "formation": int(prev["time"])})
    swing_high, swing_low = _swing_points(frame, lookback)
    for series, kind, direction in ((swing_high, "SWING_HIGH", -1),
                                    (swing_low, "SWING_LOW", 1)):
        for t, price in series.dropna().items():
            zones.append({"type": kind, "direction": direction,
                          "low": float(price), "high": float(price),
                          "knowable": knowable_at("SWING", int(t), tf),
                          "tf": tf, "formation": int(t)})
    fvgs = detect_fvg(frame)
    for index in fvgs.index[fvgs["fvg_bullish"] | fvgs["fvg_bearish"]]:
        row = fvgs.loc[index]
        prev2 = frame.iloc[index - 2]
        bullish = bool(row["fvg_bullish"])
        low = float(prev2["high"]) if bullish else float(row["high"])
        high = float(row["low"]) if bullish else float(prev2["low"])
        zones.append({"type": "FVG", "direction": 1 if bullish else -1,
                      "low": low, "high": high,
                      "knowable": int(row["time"]) + period,
                      "tf": tf, "formation": int(row["time"])})
    obs = detect_order_blocks(frame)
    for index in obs.index[obs["ob_bullish"] | obs["ob_bearish"]]:
        row = obs.loc[index]
        bullish = bool(row["ob_bullish"])
        zones.append({"type": "REJECTION_BLOCK" if row.get("pd_type") == "REJECTION_BLOCK" else "OB",
                      "direction": 1 if bullish else -1,
                      "low": float(row["ob_bottom"]), "high": float(row["ob_top"]),
                      "knowable": int(row["time"]) + period,
                      "tf": tf, "formation": int(row["time"])})
    return zones


def overlaps(zone, d1_zones):
    return any(zone["low"] <= item["high"] and zone["high"] >= item["low"]
               for item in d1_zones if item["knowable"] <= zone["knowable"])


def visit_rows(zones, frame, d1_zones, period, window, tf):
    bars = bars_of(frame)
    out = []
    for zone in zones:
        visit = first_visit(bars, zone, period)
        if visit is None:
            continue
        prior = [bar for bar in bars if zone["knowable"] < bar["time"] < visit["time"]]
        fill = classify_fill(zone, prior)
        width = zone["high"] - zone["low"]
        penetration = 0.0 if width <= 0 else max(0.0, min(1.0, (
            (zone["high"] - float(visit["low"])) if zone["direction"] == 1
            else (float(visit["high"]) - zone["low"])) / width))
        reaction = reaction_label(bars, visit["time"], zone, window, period)
        out.append({
            "tf": tf, "zone_type": zone["type"], "direction": zone["direction"],
            "low": zone["low"], "high": zone["high"],
            "knowable_utc": zone["knowable"], "formation": zone["formation"],
            "visit_time": visit["time"], "age_bars": max(0, (visit["time"] - zone["knowable"]) // period),
            "d1_overlap": bool(overlaps(zone, d1_zones)),
            "prior_fill": fill, "penetration": round(penetration, 6),
            "reaction": reaction, "window_complete": reaction != "INCOMPLETE",
            "date": datetime.fromtimestamp(visit["time"], timezone.utc).date().isoformat(),
        })
    return out


def wilson(k, n, z=1.96):
    if n <= 0:
        return [None, None]
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / den
    return [max(0, centre - half), min(1, centre + half)]


def group_stats(rows, key):
    subset = [row for row in rows if row["window_complete"] and key(row)]
    hits = sum(1 for row in subset if row["reaction"] == "REACTION")
    return {"n": len(subset), "reactions": hits,
            "p": (hits / len(subset)) if subset else None,
            "ci95": wilson(hits, len(subset)),
            "labels": dict(Counter(row["reaction"] for row in subset))}


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description="v5 Phase 1 D1/H4 zone study; research only.")
    parser.add_argument("--start", default="2024-01-01")
    parser.add_argument("--end", default="2026-11-24")
    parser.add_argument("--out", default=str(ROOT / "reports" / "v5_phase1"))
    args = parser.parse_args(argv)
    start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
    if not mt5.initialize():
        raise SystemExit(f"MT5_NO_ACCESS: {mt5.last_error()}")
    try:
        d1 = load("EURCAD", mt5.TIMEFRAME_D1, start, end, 7200)
        h4 = load("EURCAD", mt5.TIMEFRAME_H4, start, end, 7200)
    finally:
        mt5.shutdown()
    d1_zones = zones_from(d1, "D1")
    d1_rows = visit_rows(d1_zones, d1, d1_zones, D1, WINDOW, "D1")
    h4_zones = zones_from(h4, "H4")
    h4_rows = visit_rows(h4_zones, h4, d1_zones, H4, WINDOW, "H4")
    rows = d1_rows + h4_rows
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, data in (("zones.csv", d1_zones + h4_zones), ("visits.csv", rows)):
        if not data:
            continue
        with (out / name).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(data[0].keys()))
            writer.writeheader()
            writer.writerows(data)
    report = {
        "schema_version": "v5-phase1/1.0", "mode": "OBSERVE_ONLY_NO_ORDER",
        "entry_authorized": False, "symbol": "EURCAD",
        "engine_detectors_revision": "f453bf2a9d35997cec774048a7ead25237399ac9",
        "template": "v5_zone_core.py", "broker_clock": "MT5 raw broker epochs (+2h), no session conversion",
        "dates": {"start": str(start), "end": str(end)},
        "bar_counts": {"D1": len(d1), "H4": len(h4)},
        "zone_counts": dict(Counter(zone["tf"] + ":" + zone["type"] for zone in d1_zones + h4_zones)),
        "visit_counts": dict(Counter(row["tf"] + ":" + row["zone_type"] for row in rows)),
        "reaction_rule": f"within next {WINDOW} closed bars of the same TF, close reaches 50% of zone width back toward the far edge",
        "fill_rule": "INTACT/PARTIAL(25% penetration)/FILLED(far edge) before the visit",
        "exclusions": {"no_visit": len(d1_zones) + len(h4_zones) - len(rows),
                       "incomplete_window": sum(1 for row in rows if not row["window_complete"])},
        "groups": {
            "D1_with_overlap": group_stats([r for r in d1_rows], lambda r: r["d1_overlap"]),
            "D1_without_overlap": group_stats([r for r in d1_rows], lambda r: not r["d1_overlap"]),
            "H4_with_overlap": group_stats([r for r in h4_rows], lambda r: r["d1_overlap"]),
            "H4_without_overlap": group_stats([r for r in h4_rows], lambda r: not r["d1_overlap"]),
            "D1_intact": group_stats([r for r in d1_rows], lambda r: r["prior_fill"] == "INTACT"),
            "D1_partial_filled": group_stats([r for r in d1_rows],
                                             lambda r: r["prior_fill"] in ("PARTIAL", "FILLED")),
        },
        "later_dates": {
            "split": str(SPLIT),
            "D1": group_stats([r for r in d1_rows if r["date"] >= str(SPLIT)],
                              lambda r: r["d1_overlap"]),
            "H4": group_stats([r for r in h4_rows if r["date"] >= str(SPLIT)],
                              lambda r: r["d1_overlap"]),
        },
        "limits": "Zone study only: no M15 intrabar confirmation, volume, trade/TP, deployment, orders or schedule changes.",
    }
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    print("D1 bars", len(d1), "H4 bars", len(h4), "zones", len(d1_zones) + len(h4_zones),
          "visits", len(rows))
    for key in ("D1_with_overlap", "D1_without_overlap", "H4_with_overlap", "H4_without_overlap"):
        print(key, report["groups"][key]["n"], report["groups"][key]["p"])
    print("OUT", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
