#!/usr/bin/env python3
"""Mission 3/4: answer all six checklist questions per session, frozen rules."""
from __future__ import annotations

import csv
import json
from datetime import date, datetime, timezone

from common import (OUT, SYMBOL, load_all, sessions, write_csv, write_json,
                    verified_offsets)
from london_ny_core import (FIRST_HOUR_BARS, M15, classify_close, classify_fvg_visit,
                            first_closed_bar, is_ambiguous, retest_detected,
                            sustained_or_reversed, zone_id)

LATER = date(2025, 7, 1)


def read_csv(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def wilson(k, n, z=1.96):
    if n <= 0:
        return [None, None]
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / den
    return [max(0, centre - half), min(1, centre + half)]


def rate(rows, key, predicate=lambda row: True):
    subset = [row for row in rows if predicate(row)]
    hits = sum(1 for row in subset if key(row))
    return {"n": len(subset), "hits": hits,
            "p": (hits / len(subset)) if subset else None, "ci95": wilson(hits, len(subset))}


def run(query_offset=7200):
    data = load_all(query_offset)
    m15 = data[M15]["bars"]
    evidence = verified_offsets()
    session_rows = sessions(data, lambda day: evidence.get(str(day), query_offset))
    d1_refs = read_csv(OUT / "d1_references.csv")
    h4_contacts = read_csv(OUT / "h4_contacts.csv")
    answers = []
    for session in session_rows:
        day = session["date"]
        lo, ny = session["london_open_broker"], session["ny_open_broker"]
        m15_day = [bar for bar in m15 if lo <= bar["time"] < lo + 86400]
        first_london = first_closed_bar(m15_day, lo)
        london_bar = m15_day[0] if m15_day and m15_day[0]["time"] == lo else None
        london_range = [bar for bar in m15_day if lo <= bar["time"] < ny]
        first_ny = first_closed_bar(m15_day, ny)
        ny_first_hour = [bar for bar in m15_day if ny <= bar["time"] < ny + 3600]
        refs = [row for row in d1_refs if row["session"] == day and row["cutoff"] == "LONDON"]
        prior_high = next((float(row["high"]) for row in refs if row["type"] == "PRIOR_DAY_HIGH"), None)
        prior_low = next((float(row["low"]) for row in refs if row["type"] == "PRIOR_DAY_LOW"), None)
        contacts = [row for row in h4_contacts if row["date"] == day]
        london_contact = next((row for row in contacts if lo <= int(row["contact"]) < ny), None)
        fvg = {"low": float(london_contact["low"]), "high": float(london_contact["high"]),
               "direction": 1 if london_contact["direction"] == "LONG" else -1} if london_contact else None
        london_outcome = london_contact["outcome"] if london_contact else "NO_FVG_AT_OPEN"
        if london_bar and fvg and is_ambiguous(london_bar, fvg):
            london_outcome = "AMBIGUOUS"
        if london_bar and fvg and london_outcome == "NO_FVG_AT_OPEN":
            london_outcome = classify_fvg_visit(london_bar["close"], fvg)
        box_low = london_bar["low"] if london_bar else None
        box_high = london_bar["high"] if london_bar else None
        range_low = min((bar["low"] for bar in london_range), default=None)
        range_high = max((bar["high"] for bar in london_range), default=None)
        ny_close = first_ny["close"] if first_ny else None
        relative = classify_close(ny_close, box_low, box_high, fvg) if ny_close and box_low else {
            "box": "UNAVAILABLE", "fvg": "UNAVAILABLE"}
        ny_verdict = sustained_or_reversed(
            {"outcome": london_outcome, "direction": fvg["direction"] if fvg else 1},
            [bar["close"] for bar in ny_first_hour[:FIRST_HOUR_BARS]],
            fvg["low"] if fvg else 0, fvg["high"] if fvg else 0) if fvg else "UNAVAILABLE"
        break_level = range_high if ny_close and range_high and ny_close > range_high else (
            range_low if ny_close and range_low and ny_close < range_low else None)
        retest = retest_detected(m15_day, break_level, first_ny["time"]) if break_level and first_ny else False
        answers.append({
            "date": day, "verified": session["verified"],
            "london_open_broker": lo, "ny_open_broker": ny,
            "q1_prior_day_high": prior_high, "q1_prior_day_low": prior_low,
            "q1_nearest_fvg_id": london_contact["id"] if london_contact else None,
            "q1_fvg_low": fvg["low"] if fvg else None, "q1_fvg_high": fvg["high"] if fvg else None,
            "q1_d1_overlap": (london_contact["active_d1_overlap"] == "True")
                             if london_contact else None,
            "q2_first_london_m15_open": london_bar["time"] if london_bar else None,
            "q2_box_low": box_low, "q2_box_high": box_high,
            "q3_london_outcome": london_outcome,
            "q4_london_range_low": range_low, "q4_london_range_high": range_high,
            "q5_ny_first_close": ny_close, "q5_vs_box": relative["box"],
            "q5_vs_range": ("ABOVE" if ny_close and range_high and ny_close > range_high
                            else "BELOW" if ny_close and range_low and ny_close < range_low
                            else "INSIDE" if ny_close else "UNAVAILABLE"),
            "q5_vs_fvg": relative["fvg"],
            "q6_ny_verdict": ny_verdict, "q6_break_level": break_level,
            "q6_retest": retest,
            "coverage": "COMPLETE" if (london_bar and first_ny and len(ny_first_hour) == FIRST_HOUR_BARS)
                        else "INCOMPLETE",
        })
    write_csv(OUT / "sessions.csv", answers)
    primary = [row for row in answers if row["verified"]]
    exploratory = [row for row in answers if not row["verified"]]
    later = [row for row in answers if row["date"] >= str(LATER)]
    summary = {
        "schema_version": "london-ny-quant/1.0", "symbol": SYMBOL,
        "mode": "OBSERVE_ONLY_NO_ORDER", "entry_authorized": False,
        "frozen_rules": {
            "first_bar": "first M15 strictly after the session open candle",
            "london_outcome": "first contact close vs FVG using v5 direction-aware categories",
            "ny_verdict": "SUSTAINED if all first-hour closes remain out on London reaction side; REVERSED if any close beyond far edge; else RANGE",
            "retest": "later closed M15 touches broken level and closes on broken side",
            "horizon": f"{FIRST_HOUR_BARS} closed M15 bars after NY open",
        },
        "primary_verified_sessions": len(primary), "exploratory_sessions": len(exploratory),
        "later_date_split": str(LATER),
        "rates": {
            "london_rejection": rate(primary, lambda r: r["q3_london_outcome"] == "REJECTION"),
            "london_ambiguity": rate(primary, lambda r: r["q3_london_outcome"] == "AMBIGUOUS"),
            "ny_sustained": rate(primary, lambda r: r["q6_ny_verdict"] == "SUSTAINED"),
            "ny_reversed": rate(primary, lambda r: r["q6_ny_verdict"] == "REVERSED"),
            "ny_retest": rate(primary, lambda r: r["q6_retest"] is True),
            "ny_sustained_with_d1_overlap": rate(primary, lambda r: r["q6_ny_verdict"] == "SUSTAINED",
                                                 lambda r: r["q1_d1_overlap"] is True),
            "ny_sustained_without_d1_overlap": rate(primary, lambda r: r["q6_ny_verdict"] == "SUSTAINED",
                                                    lambda r: r["q1_d1_overlap"] is False),
        },
        "later_dates": {
            "sessions": len(later),
            "ny_sustained": rate(later, lambda r: r["q6_ny_verdict"] == "SUSTAINED"),
            "ny_reversed": rate(later, lambda r: r["q6_ny_verdict"] == "REVERSED"),
        },
        "exclusions": {
            "incomplete_coverage": sum(1 for row in answers if row["coverage"] == "INCOMPLETE"),
            "no_fvg": sum(1 for row in answers if row["q3_london_outcome"] == "NO_FVG_AT_OPEN"),
        },
    }
    write_json(OUT / "summary.json", summary)
    print("sessions", len(answers), "primary", len(primary), "exploratory", len(exploratory))
    print("primary rates", {k: v["p"] for k, v in summary["rates"].items()})
    return answers


if __name__ == "__main__":
    run()
