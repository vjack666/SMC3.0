#!/usr/bin/env python3
"""Mission 1/4: D1 reference levels and zones at every session cutoff."""
from __future__ import annotations

import sys
from datetime import date, datetime, timezone
from pathlib import Path

from common import (OUT, SYMBOL, load_all, sessions, write_csv, write_json,
                    verified_offsets, broker_evidence)
from london_ny_core import london_ny_cutoffs
from v5_phase1_zones import zones_from
from v5_revision_core import active_at, d1_id


def run(query_offset=7200):
    data = load_all(query_offset)
    d1_bars = data[86400]["bars"]
    evidence = verified_offsets()
    current_tick = broker_evidence()
    session_rows = sessions(data, lambda day: evidence.get(str(day), query_offset))
    references = []
    for session in session_rows:
        day = date.fromisoformat(session["date"])
        index = next((i for i, bar in enumerate(d1_bars)
                      if datetime.fromtimestamp(bar["time"], timezone.utc).date() == day), None)
        if index is None or index == 0:
            continue
        prior = d1_bars[index - 1]
        cuts = london_ny_cutoffs(day)
        closes = [(bar["time"], bar["close"]) for bar in d1_bars
                  if bar["time"] <= session["london_open_broker"]]
        for kind, value in (("PRIOR_DAY_HIGH", prior["high"]), ("PRIOR_DAY_LOW", prior["low"])):
            references.append({
                "session": session["date"], "cutoff": "LONDON", "type": kind,
                "id": d1_id("D1", prior["time"], kind), "direction": -1 if "HIGH" in kind else 1,
                "low": value, "high": value, "source_time": prior["time"],
                "knowable": prior["time"] + 86400,
                "active_at_cutoff": active_at({"knowable": prior["time"] + 86400, "low": value,
                                               "high": value,
                                               "direction": -1 if "HIGH" in kind else 1,
                                               "far": value},
                                              session["london_open_broker"], closes),
                "verified": session["verified"],
            })
        for zone in zones_from(data[86400]["frame"], "D1"):
            if zone["type"] not in ("FVG", "OB", "REJECTION_BLOCK", "SWING_HIGH", "SWING_LOW"):
                continue
            knowable = zone["knowable"]
            if knowable > session["london_open_broker"]:
                continue
            far = zone["low"] if zone["direction"] == 1 else zone["high"]
            refs = dict(zone)
            refs.update({
                "session": session["date"], "cutoff": "LONDON",
                "id": d1_id("D1", zone["formation"], zone["type"]),
                "source_time": zone["formation"], "knowable": knowable,
                "active_at_cutoff": active_at({"knowable": knowable, "low": zone["low"],
                                               "high": zone["high"],
                                               "direction": zone["direction"], "far": far}, session["london_open_broker"], closes),
                "verified": session["verified"],
            })
            references.append(refs)
    write_csv(OUT / "d1_references.csv", references)
    write_json(OUT / "d1_references.json", {
        "schema_version": "london-ny-d1/1.0", "symbol": SYMBOL,
        "broker_offset_evidence": evidence, "current_tick_offset": current_tick,
        "bar_counts": {str(period): len(value["bars"]) for period, value in data.items()},
        "coverage": {str(period): {"first": value["first"], "last": value["last"],
                                   "gaps": len(value["gaps"])} for period, value in data.items()},
        "reference_count": len(references), "references": references,
    })
    print("D1 references", len(references), "sessions", len(session_rows))
    return references


if __name__ == "__main__":
    run()
