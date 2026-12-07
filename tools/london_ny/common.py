"""Shared data contract and MT5 loading for the London→NY replay."""
from __future__ import annotations

import csv
import json
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (str(ROOT), str(ROOT / "tools"), str(ROOT / "data" / "ict2")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import MetaTrader5 as mt5  # noqa: E402
import pandas as pd  # noqa: E402
from sesiones import mt5_offset  # noqa: E402
from london_ny_core import M15, london_ny_cutoffs  # noqa: E402

OUT = ROOT / "reports" / "london_ny_replay"
SYMBOL = "EURCAD"
TF = {mt5.TIMEFRAME_D1: 86400, mt5.TIMEFRAME_H4: 14400, mt5.TIMEFRAME_M15: M15}


def verified_offsets():
    evidence = {}
    base = ROOT / "reports" / "ict3_london" / "snapshots"
    for folder in sorted(base.glob("????-??-??/london_0815")):
        path = folder / "freshness_report.json"
        if path.is_file():
            value = json.loads(path.read_text(encoding="utf-8")).get("broker_clock_offset_seconds")
            if value in (0, 7200, 10800):
                evidence[folder.parent.name] = int(value)
    return evidence


def broker_evidence():
    fresh = mt5.symbol_info_tick("EURUSD")
    return mt5_offset(int(fresh.time), datetime.now(timezone.utc)) if fresh else None


def load_all(query_offset=7200):
    """Full available MT5 history; no arbitrary date cap."""
    if not mt5.initialize():
        raise RuntimeError(f"MT5_NO_ACCESS: {mt5.last_error()}")
    result = {}
    try:
        for tf, period in TF.items():
            count = 100000 if period == M15 else 10000
            rows = mt5.copy_rates_from_pos(SYMBOL, tf, 0, count)
            if rows is None:
                raise RuntimeError(f"NO_HISTORY tf={tf}")
            frame = pd.DataFrame({
                "time": [int(row["time"]) for row in rows],
                "open": [float(row["open"]) for row in rows],
                "high": [float(row["high"]) for row in rows],
                "low": [float(row["low"]) for row in rows],
                "close": [float(row["close"]) for row in rows],
            }).drop_duplicates("time").sort_values("time").reset_index(drop=True)
            now_broker = int(datetime.now(timezone.utc).timestamp()) + query_offset
            frame = frame[frame["time"] + period <= now_broker].reset_index(drop=True)
            frame["real_utc"] = frame["time"] - query_offset
            gaps = [(int(a["time"]), int(b["time"])) for a, b in
                    zip(frame.to_dict("records"), frame.to_dict("records")[1:])
                    if int(b["time"]) - int(a["time"]) != period]
            result[period] = {"frame": frame, "bars": frame.to_dict("records"),
                              "gaps": gaps, "first": int(frame["time"].iloc[0]),
                              "last": int(frame["time"].iloc[-1])}
    finally:
        mt5.shutdown()
    return result


def sessions(data, offset_for_date):
    """One row per weekday with both session opens, broker epochs and verification."""
    evidence = verified_offsets()
    d1 = data[86400]["bars"]
    first_day = datetime.fromtimestamp(d1[0]["time"], timezone.utc).date()
    last_day = datetime.fromtimestamp(d1[-1]["time"], timezone.utc).date()
    rows = []
    current = first_day
    while current <= last_day:
        if current.weekday() < 5:
            cuts = london_ny_cutoffs(current)
            offset = offset_for_date(current)
            rows.append({
                "date": current.isoformat(),
                "london_open_utc": int(cuts["london_open_utc"].timestamp()),
                "ny_open_utc": int(cuts["ny_open_utc"].timestamp()),
                "london_open_broker": int(cuts["london_open_utc"].timestamp()) + offset,
                "ny_open_broker": int(cuts["ny_open_utc"].timestamp()) + offset,
                "broker_offset": offset,
                "verified": str(current) in evidence,
            })
        current += timedelta(days=1)
    return rows


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8", newline="\n")
