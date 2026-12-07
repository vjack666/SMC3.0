#!/usr/bin/env python3
"""v5 Phase 1 REVISION: H4 FVG-only first contacts, active D1 overlap, frozen outcomes.

Research only. Preserves reports/v5_phase1 and all earlier versions. Reuses the
verified MT5 loader/detectors and v5_revision_core.py. No M15/M5, volume,
entries, stops, targets, orders, deployment or push.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for entry in (str(ROOT), str(TOOLS), str(ROOT / "data" / "ict2")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import MetaTrader5 as mt5  # noqa: E402
from v5_phase1_zones import load, zones_from  # noqa: E402
from v5_revision_core import (H4, active_at, contact_bar, d1_id, fvg_from_three,
                              outcome_at, overlap_with, valid_fvg_formation)  # noqa: E402
from v5_zone_core import classify_fill  # noqa: E402

LATER = date(2025, 7, 1)
ZONE_TYPES = {"FVG", "OB", "REJECTION_BLOCK"}


def d1_references(frame):
    raw = zones_from(frame, "D1")
    zones, levels = [], []
    for item in raw:
        row = dict(item)
        row["id"] = d1_id("D1", row["formation"], row["type"])
        row["far"] = row["low"] if row.get("direction", 1) == 1 else row["high"]
        if row["type"] in ZONE_TYPES:
            zones.append(row)
        else:
            levels.append(row)
    return zones, levels


def h4_fvgs(frame):
    bars = frame.to_dict("records")
    zones = []
    for index in range(2, len(bars)):
        if not valid_fvg_formation(bars, index):
            continue
        zone = fvg_from_three(bars, index)
        if zone:
            zones.append(zone)
    return zones, bars


def wilson(k, n, z=1.96):
    if n <= 0:
        return [None, None]
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / den
    return [max(0, centre - half), min(1, centre + half)]


def stats(rows, predicate=lambda row: True):
    subset = [row for row in rows if row["window_complete"] and row["outcome"] != "AMBIGUOUS"
              and predicate(row)]
    hits = sum(1 for row in subset if row["outcome"] == "REJECTION")
    return {"n": len(subset), "rejections": hits,
            "p": (hits / len(subset)) if subset else None,
            "ci95": wilson(hits, len(subset)),
            "outcomes": dict(Counter(row["outcome"] for row in subset))}


def difference(a, b):
    if a["p"] is None or b["p"] is None:
        return {"difference_pp": None, "ci95": [None, None], "note": "SAMPLE_TOO_SMALL"}
    se = (a["p"] * (1 - a["p"]) / a["n"] + b["p"] * (1 - b["p"]) / b["n"]) ** 0.5
    diff = 100 * (a["p"] - b["p"])
    return {"difference_pp": diff, "ci95": [diff - 196 * se, diff + 196 * se]}


def build_visits(zones, bars, d1_zones, d1_levels, d1_closes, period):
    rows, excluded = [], []
    for zone in zones:
        contact = contact_bar(bars, zone, period)
        if contact is None:
            excluded.append({"id": zone["id"], "reason": "NO_FIRST_CONTACT"})
            continue
        prior = [bar for bar in bars if zone["confirm"] <= bar["time"] < contact["time"]]
        fill = classify_fill({"low": zone["low"], "high": zone["high"],
                              "direction": zone["direction"]}, prior)
        active = overlap_with(zone, d1_zones, contact["time"], d1_closes)
        inactive = [item for item in d1_zones
                    if not active_at(item, contact["time"], d1_closes)
                    and float(zone["low"]) <= float(item["high"])
                    and float(zone["high"]) >= float(item["low"])]
        amber = any(float(contact["low"]) < zone["low"] and float(contact["high"]) > zone["high"]
                    for _ in [0])
        after = [bar for bar in bars if bar["time"] > contact["time"]][:3]
        outcome = outcome_at(after, zone, period)
        width = zone["width"]
        half = 0.5 * width
        max_pen = max([0.0] + [((zone["high"] - float(b["low"])) if zone["direction"] == 1
                                else (float(b["high"]) - zone["low"])) / width
                               for b in after])
        max_away = max([0.0] + [((float(b["close"]) - zone["high"]) if zone["direction"] == 1
                                 else (zone["low"] - float(b["close"]))) / width
                                for b in after])
        proximity = min((min(abs(float(contact["high"]) - float(level["low"])),
                             abs(float(contact["low"]) - float(level["high"])))
                         for level in d1_levels), default=None)
        final_outcome = "AMBIGUOUS" if amber else outcome
        rows.append({
            "id": zone["id"], "direction": "LONG" if zone["direction"] == 1 else "SHORT",
            "low": zone["low"], "high": zone["high"], "width_pips": round(width * 10000, 2),
            "formation": "|".join(str(t) for t in zone["formation"]),
            "confirm": zone["confirm"], "knowable": zone["knowable"],
            "contact": contact["time"],
            "date": datetime.fromtimestamp(contact["time"], timezone.utc).date().isoformat(),
            "age_h4": (contact["time"] - zone["confirm"]) // period,
            "prior_fill": fill,
            "active_overlap": bool(active),
            "overlap_ids": "|".join(item["id"] for item in active),
            "overlap_types": "|".join(item["type"] for item in active),
            "overlap_bounds": "|".join(f"{item['overlap_low']:.5f}-{item['overlap_high']:.5f}"
                                       for item in active),
            "d1_level_proximity": None if proximity is None else round(proximity, 6),
            "inactive_overlap_ids": "|".join(item["id"] for item in inactive),
            "ambiguous_contact": bool(amber),
            "outcome": final_outcome,
            "window_complete": final_outcome not in ("AMBIGUOUS", "INCOMPLETE"),
            "max_penetration": round(max_pen, 6), "max_excursion_away": round(max_away, 6),
            "event_time": after[0]["time"] if after else None,
        })
    return rows, excluded


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="v5 revision: H4 FVG-only first contacts; research only.")
    parser.add_argument("--start", default="2024-01-01")
    parser.add_argument("--end", default="2026-11-24")
    parser.add_argument("--out", default=str(ROOT / "reports" / "v5_phase1_revision"))
    args = parser.parse_args(argv)
    start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
    if not mt5.initialize():
        raise SystemExit(f"MT5_NO_ACCESS: {mt5.last_error()}")
    try:
        d1 = load("EURCAD", mt5.TIMEFRAME_D1, start, end, 7200)
        h4 = load("EURCAD", mt5.TIMEFRAME_H4, start, end, 7200)
    finally:
        mt5.shutdown()
    d1_zones, d1_levels = d1_references(d1)
    d1_closes = [(int(row["time"]), float(row["close"])) for _, row in d1.iterrows()]
    zones, bars = h4_fvgs(h4)
    visits, excluded = build_visits(zones, bars, d1_zones, d1_levels, d1_closes, H4)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, data in (("zones.csv", zones), ("visits.csv", visits)):
        if not data:
            continue
        with (out / name).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(data[0].keys()))
            writer.writeheader()
            writer.writerows(data)

    later = [row for row in visits if row["date"] >= str(LATER)]
    report = {
        "schema_version": "v5-phase1-revision/1.0", "mode": "OBSERVE_ONLY_NO_ORDER",
        "entry_authorized": False, "symbol": "EURCAD",
        "preserves": ["reports/v5_phase1", "reports/ny_box_full", "reports/ny_box_v2"],
        "detectors": "verified ICT2 f453bf2a9d35997cec774048a7ead25237399ac9 via v5_phase1_zones",
        "clock": "MT5 raw broker epochs (+2h); no session conversion",
        "dates": {"start": str(start), "end": str(end), "later_split": str(LATER)},
        "bar_counts": {"D1": len(d1), "H4": len(h4)},
        "warmup": "three contiguous closed H4 candles; first bar index 2",
        "h4_fvg_count": len(zones), "first_contact_count": len(visits),
        "excluded": excluded,
        "frozen_outcomes": {
            "REJECTION": "close >= upper+half-width (long) or <= lower-half-width (short)",
            "DEEPER_PENETRATION": "close beyond midpoint but not beyond far edge",
            "INVALIDATION": "close beyond far edge",
            "UNRESOLVED": "no threshold within 3 closed bars after contact",
            "AMBIGUOUS": "single bar spans both away and far-edge thresholds",
            "INCOMPLETE": "fewer than 3 contiguous closed bars after contact",
            "precedence": "AMBIGUOUS > INVALIDATION > DEEPER > REJECTION > UNRESOLVED",
            "contact_bar_counted": False,
        },
        "groups": {
            "active_overlap": stats(visits, lambda r: r["active_overlap"]),
            "no_active_overlap": stats(visits, lambda r: not r["active_overlap"]),
            "long_overlap": stats(visits, lambda r: r["active_overlap"] and r["direction"] == "LONG"),
            "short_overlap": stats(visits, lambda r: r["active_overlap"] and r["direction"] == "SHORT"),
            "intact": stats(visits, lambda r: r["prior_fill"] == "INTACT"),
            "partial_filled": stats(visits, lambda r: r["prior_fill"] in ("PARTIAL", "FILLED")),
        },
        "difference_pp": difference(stats(visits, lambda r: r["active_overlap"]),
                                    stats(visits, lambda r: not r["active_overlap"])),
        "later_dates": {
            "active_overlap": stats(later, lambda r: r["active_overlap"]),
            "no_active_overlap": stats(later, lambda r: not r["active_overlap"]),
            "difference_pp": difference(stats(later, lambda r: r["active_overlap"]),
                                        stats(later, lambda r: not r["active_overlap"])),
            "previously_inspected": True,
        },
        "reconciliation": {
            "original_pooled_visits": 12076,
            "original_pooled_rate": 0.629,
            "revision_reason": "mixed H4 zone types and repeated visits; no active-D1 check; deeper penetration counted as rejection",
            "revision_fvg_first_contacts": len(visits),
            "excluded_from_rate": len(excluded) + sum(
                1 for row in visits if row["outcome"] in ("AMBIGUOUS", "INCOMPLETE")),
            "outcome_breakdown": dict(Counter(row["outcome"] for row in visits)),
            "overlap_breakdown": dict(Counter(str(row["active_overlap"]) for row in visits)),
            "inactive_overlap_visits": sum(1 for row in visits if row["inactive_overlap_ids"]),
            "usable_for_rates": sum(1 for row in visits if row["window_complete"]),
            "date_clusters": dict(Counter(row["date"][:7] for row in visits)),
        },
        "limits": "Observational; not an FVG-only finding from the earlier pooled report. No M15/M5, volume, entries, stops, targets, orders or deployment.",
    }
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    (out / "template_fields.json").write_text(json.dumps({
        "id": "stable hash of tf+formation+type", "direction": "LONG/SHORT",
        "low": "zone lower bound", "high": "zone upper bound",
        "width_pips": "(high-low)*10000", "formation": "three contiguous closed bar opens",
        "confirm": "close time of third formation bar", "knowable": "same as confirm",
        "contact": "first closed bar overlapping zone at/after confirm",
        "age_h4": "bars since confirm", "prior_fill": "INTACT/PARTIAL/FILLED before contact",
        "active_overlap": "D1 zone confirmed and active at contact",
        "overlap_ids/types/bounds": "matching active D1 zones",
        "d1_level_proximity": "separate PDH/PDL/swing distance",
        "ambiguous_contact": "bar spans both boundaries",
        "outcome": "frozen category", "window_complete": "3 contiguous bars",
        "max_penetration": "deepest fraction of width", "max_excursion_away": "outward close fraction",
        "event_time": "first outcome bar",
    }, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print("H4 FVGs", len(zones), "first contacts", len(visits), "excluded", len(excluded))
    for key in ("active_overlap", "no_active_overlap"):
        print(key, report["groups"][key]["n"], report["groups"][key]["p"])
    print("difference_pp", report["difference_pp"])
    print("later", report["later_dates"]["active_overlap"]["n"],
          report["later_dates"]["active_overlap"]["p"])
    print("OUT", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
