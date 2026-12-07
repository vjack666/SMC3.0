#!/usr/bin/env python3
"""Mission 2/4: H4 FVG zones, first contacts and active D1 overlap at cutoffs."""
from __future__ import annotations

import json
from datetime import date, datetime, timezone

from common import (OUT, SYMBOL, load_all, sessions, write_csv, write_json,
                    verified_offsets)
from london_ny_core import M15, london_ny_cutoffs
from v5_revision_core import (H4, active_at, contact_bar, fvg_from_three,
                              outcome_at, overlap_with, valid_fvg_formation)
from v5_zone_core import classify_fill


def d1_zones_for_cutoff(d1_bars, cutoff):
    raw = []
    for index, bar in enumerate(d1_bars):
        if index == 0:
            continue
        prev = d1_bars[index - 1]
        if prev["time"] + 86400 > cutoff:
            continue
        for kind in ("FVG", "OB", "REJECTION_BLOCK"):
            raw.append({"low": prev["low"], "high": prev["high"], "direction": 1,
                        "knowable": prev["time"] + 86400, "type": kind, "id": kind})
    closes = [(bar["time"], bar["close"]) for bar in d1_bars if bar["time"] <= cutoff]
    return [row for row in raw if active_at(row, cutoff, closes)]


def run(query_offset=7200):
    data = load_all(query_offset)
    h4_bars = data[H4]["bars"]
    d1_bars = data[86400]["bars"]
    m15_bars = data[M15]["bars"]
    evidence = verified_offsets()
    session_rows = sessions(data, lambda day: evidence.get(str(day), query_offset))
    zones, visits, exclusions = [], [], []
    for index in range(2, len(h4_bars)):
        if not valid_fvg_formation(h4_bars, index):
            continue
        zone = fvg_from_three(h4_bars, index)
        if not zone:
            continue
        zones.append(zone)
        contact = contact_bar(h4_bars, zone, H4)
        if contact is None:
            exclusions.append({"id": zone["id"], "reason": "NO_FIRST_CONTACT"})
            continue
        prior = [bar for bar in h4_bars if zone["confirm"] <= bar["time"] < contact["time"]]
        fill = classify_fill({"low": zone["low"], "high": zone["high"],
                              "direction": zone["direction"]}, prior)
        after = [bar for bar in h4_bars if bar["time"] > contact["time"]][:3]
        outcome = outcome_at(after, zone, H4)
        m15 = [bar for bar in m15_bars if contact["time"] <= bar["time"] < contact["time"] + M15]
        overd1 = overlap_with(zone, d1_zones_for_cutoff(d1_bars, contact["time"]),
                              contact["time"], [(b["time"], b["close"]) for b in d1_bars
                                                if b["time"] <= contact["time"]])
        visits.append({
            "id": zone["id"], "direction": "LONG" if zone["direction"] == 1 else "SHORT",
            "low": zone["low"], "high": zone["high"],
            "width_pips": round((zone["high"] - zone["low"]) * 10000, 2),
            "formation": "|".join(str(t) for t in zone["formation"]),
            "confirm": zone["confirm"], "knowable": zone["knowable"],
            "contact": contact["time"], "prior_fill": fill,
            "outcome": outcome, "window_complete": outcome != "INCOMPLETE",
            "m15_resolution_available": bool(m15),
            "m15_bars": "|".join(str(bar["time"]) for bar in m15),
            "active_d1_overlap": bool(overd1),
            "d1_overlap_ids": "|".join(row["id"] for row in overd1),
            "date": datetime.fromtimestamp(contact["time"], timezone.utc).date().isoformat(),
            "verified": str(datetime.fromtimestamp(contact["time"], timezone.utc).date()) in evidence,
        })
    write_csv(OUT / "h4_fvgs.csv", zones)
    write_csv(OUT / "h4_contacts.csv", visits)
    write_json(OUT / "h4_fvgs.json", {
        "schema_version": "london-ny-h4/1.0", "symbol": SYMBOL,
        "zone_count": len(zones), "contact_count": len(visits), "exclusions": exclusions,
        "rule": "three contiguous closed H4 candles; first contact at/after confirmation; M15 only reconciles intrabar order",
    })
    print("H4 zones", len(zones), "contacts", len(visits), "excluded", len(exclusions))
    return visits


if __name__ == "__main__":
    run()
