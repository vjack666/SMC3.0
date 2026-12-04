import argparse
import csv
import glob
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ict import analyze_cached
from ict3_confirm import attach_confirmations


PROFILE = ("D1", "H4", "H1", "M15")
SECONDS = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900, "M5": 300, "M1": 60}


def iso_to_epoch(value):
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())


def load_series(directory, symbol, timeframe, cutoff=None, warmup=550):
    exact = directory / f"{symbol}_{timeframe}_20241201_20261204_UTC.csv"
    files = [exact]
    if not exact.exists():
        files = [Path(p) for p in sorted(glob.glob(str(directory / f"{symbol}_{timeframe}_20241201_20261204_UTC_part*.csv")))]
    if not files:
        raise FileNotFoundError(f"No CSV found for {symbol} {timeframe}")

    rows = {}
    for file in files:
        with file.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                epoch = int(row["time_epoch_utc"])
                rows[epoch] = (
                    epoch,
                    float(row["open"]),
                    float(row["high"]),
                    float(row["low"]),
                    float(row["close"]),
                )
    keys = [key for key in sorted(rows) if cutoff is None or key <= cutoff]
    if cutoff is not None:
        keys = keys[-warmup:]
    return tuple(rows[key] for key in keys)


def replay(directory, symbol, cutoff):
    history = tuple(
        (tf, load_series(directory, symbol, tf, cutoff=cutoff))
        for tf in PROFILE
    )
    result = analyze_cached(history, "M15", cutoff, symbol=symbol, digits=5)

    block = result.get("ict3")
    if block and any(event.get("current_state") == "RETESTING_POI" for event in block.get("events", [])):
        lower_bars = {
            tf: load_series(directory, symbol, tf, cutoff=cutoff)
            for tf in ("M5", "M1")
        }
        attach_confirmations(result, (5, 1e-5, lower_bars,()), cutoff, digits=5)

    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--symbol", required=True, choices=("EURUSD", "GBPUSD"))
    parser.add_argument("--cutoff", required=True, help="UTC ISO timestamp")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    cutoff = iso_to_epoch(args.cutoff)
    result = replay(Path(args.data).resolve(), args.symbol, cutoff)
    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(json.dumps({"symbol": args.symbol, "cutoff": args.cutoff, "cutoff_epoch": cutoff,
                      "output": str(output), "entry_authorized": result.get("ict3", {}).get("entry_authorized", False)},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
