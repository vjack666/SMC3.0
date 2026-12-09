"""Verify the MT5 partitions of an existing ICT3 history archive offline."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys


SCHEMA = "ict3-market-history-archive/1.0"
PERIODS = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900}
MONTH_PATH = re.compile(r"(\d{4})/(0[1-9]|1[0-2])/MT5/([A-Z0-9]+)_(D1|H4|H1|M15)\.csv")
CSV_FIELDS = ("time_mt5_epoch", "time_mt5_clock", "open", "high", "low", "close",
              "tick_volume", "spread", "real_volume")
WEEK_SECONDS = 7 * 86400


def broker_time(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def partition_stats(root, path, entry, month, period):
    file = (root / path).resolve()
    if not file.is_relative_to(root):
        raise ValueError("partition resolves outside the archive")

    data = file.read_bytes()
    if hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError("SHA-256 mismatch")

    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    if tuple(reader.fieldnames or ()) != CSV_FIELDS:
        raise ValueError("unexpected MT5 column layout")

    epochs = []
    for row in reader:
        line = reader.line_num
        try:
            if None in row or None in row.values():
                raise ValueError("unexpected field count")
            epoch = int(row["time_mt5_epoch"])
            clock = row["time_mt5_clock"]
            if clock != broker_time(epoch) or clock[:7] != month or epoch % period:
                raise ValueError("timestamp, partition month or timeframe grid mismatch")
            if epochs and epoch <= epochs[-1]:
                raise ValueError("duplicate or out-of-order candle")
            opened, high, low, closed = (float(row[k]) for k in ("open", "high", "low", "close"))
            if (not all(math.isfinite(x) and x > 0 for x in (opened, high, low, closed))
                    or not low <= min(opened, closed) <= max(opened, closed) <= high):
                raise ValueError("invalid OHLC")
            if any(int(row[k]) < 0 for k in ("tick_volume", "spread", "real_volume")):
                raise ValueError("negative volume or spread")
        except (ValueError, OverflowError, OSError) as exc:
            raise ValueError(f"row {line}: {exc}") from exc
        epochs.append(epoch)

    if not epochs:
        raise ValueError("empty partition")
    return epochs, len(data)


def series_stats(epochs, period):
    gaps = [(prev, curr) for prev, curr in zip(epochs, epochs[1:]) if curr - prev > period]
    return {
        "rows": len(epochs),
        "duplicates": len(epochs) - len(set(epochs)),
        "invalid_ohlc_rows": 0,
        "first_timestamp": broker_time(epochs[0]),
        "last_timestamp": broker_time(epochs[-1]),
        "gaps_over_one_bar": len(gaps),
        "largest_gap_seconds": max((end - start for start, end in gaps), default=0),
    }, gaps


def summary_differences(expected, actual):
    return [key for key, value in actual.items() if expected.get(key) != value]


def verify_archive(root):
    root = root.resolve()
    manifest_file = (root / "manifest.json").resolve()
    if not manifest_file.is_relative_to(root):
        raise ValueError("manifest resolves outside the archive")
    raw = manifest_file.read_bytes()
    manifest = json.loads(raw.decode("utf-8-sig"))
    if manifest.get("schema") != SCHEMA or set(manifest["timeframes"]) != set(PERIODS):
        raise ValueError("expected the ICT3 history archive manifest with D1/H4/H1/M15")

    parts = {}
    totals = {}
    issues = []
    rows_by_series = defaultdict(list)
    excluded_partitions = Counter()
    for entry in manifest["coverage"]:
        key = entry["symbol"], entry["timeframe"]
        path = entry.get("path")
        if entry["source"] != "MT5":
            if path:
                excluded_partitions[entry["source"]] += 1
            continue
        if key[1] not in PERIODS:
            issues.append(f"{key}: unsupported MT5 timeframe")
            continue
        if not path:
            if key in totals or entry.get("partition") != "TOTAL":
                issues.append(f"{key}: duplicate or invalid TOTAL entry")
            else:
                totals[key] = entry
            continue
        match = MONTH_PATH.fullmatch(path)
        if not match or match.groups()[2:] != key or path in parts:
            issues.append(f"{path}: duplicate path or invalid MT5 partition path")
            continue
        parts[path] = entry

    present = {p.relative_to(root).as_posix() for p in root.glob("*/*/MT5/*.csv")}
    for path in sorted(present - parts.keys()):
        issues.append(f"{path}: file absent from manifest")

    matched = 0
    byte_count = 0
    rows_by_timeframe = Counter()
    for path, entry in sorted(parts.items()):
        symbol, tf = entry["symbol"], entry["timeframe"]
        try:
            epochs, size = partition_stats(root, path, entry, path[:7].replace("/", "-"),
                                           PERIODS[tf])
            stats, _ = series_stats(epochs, PERIODS[tf])
            differences = summary_differences(entry, stats)
            if differences:
                raise ValueError("manifest differs in " + ", ".join(differences))
        except (KeyError, ValueError, OSError, csv.Error) as exc:
            issues.append(f"{path}: {exc}")
            continue
        matched += 1
        byte_count += size
        rows_by_timeframe[tf] += len(epochs)
        rows_by_series[symbol, tf].extend(epochs)

    series = []
    long_gaps = []
    for symbol, tf in sorted(rows_by_series.keys() | totals.keys()):
        key = symbol, tf
        epochs = rows_by_series[key]
        if not epochs or key not in totals:
            issues.append(f"{symbol}/{tf}: missing matching partitions or TOTAL")
            continue
        if any(current <= previous for previous, current in zip(epochs, epochs[1:])):
            issues.append(f"{symbol}/{tf}: duplicate or out-of-order timestamps between months")
            continue
        stats, gaps = series_stats(epochs, PERIODS[tf])
        differences = summary_differences(totals[key], stats)
        if differences:
            issues.append(f"{symbol}/{tf}: TOTAL differs in " + ", ".join(differences))
        series.append({"symbol": symbol, "timeframe": tf, **stats})
        for start, end in gaps:
            if end - start > WEEK_SECONDS:
                long_gaps.append({
                    "symbol": symbol, "timeframe": tf,
                    "before_broker_clock": broker_time(start),
                    "after_broker_clock": broker_time(end), "seconds": end - start,
                })

    symbols = sorted({item["symbol"] for item in series})
    universe = manifest["universe"]
    declared_mt5_symbols = universe["mt5_symbols"]
    catalog_symbols = universe["catalog_symbols"]
    if (not parts or len(symbols) != declared_mt5_symbols
            or len(series) != declared_mt5_symbols * len(PERIODS)):
        issues.append("MT5 partition/series inventory differs from the declared universe")
    # File integrity cannot establish complete broker session coverage.
    coverage = ("UNVERIFIED" if issues else
                "PARTIAL" if long_gaps or len(symbols) < catalog_symbols else "UNVERIFIED")
    return {
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "manifest_created_at_utc": manifest["created_at_utc"],
        "integrity": "FAIL" if issues else "PASS",
        "coverage": coverage,
        "replay_utc_eligibility": "UNVERIFIED",
        "reasons_replay_utc_unverified": [
            "Time keys are raw broker wall-clock values. An independently verified "
            "offset history and broker session calendar are required.",
            "File integrity and declared broker metadata do not authenticate the originating account.",
        ],
        "declared_mt5_server": manifest["sources"]["MT5"]["server"],
        "catalog_symbols": catalog_symbols,
        "mt5_symbols": symbols,
        "declared_files": len(parts),
        "verified_files": matched,
        "verified_bytes": byte_count,
        "verified_rows": sum(rows_by_timeframe.values()),
        "verified_rows_by_timeframe": dict(rows_by_timeframe),
        "excluded_partitions_by_provider": dict(excluded_partitions),
        "observed_gaps_over_one_bar": sum(item["gaps_over_one_bar"] for item in series),
        "gaps_over_seven_days": long_gaps,
        "series": series,
        "issues": issues,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="existing directory containing manifest.json")
    args = parser.parse_args()
    try:
        report = verify_archive(args.archive)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"Cannot verify archive: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["integrity"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
