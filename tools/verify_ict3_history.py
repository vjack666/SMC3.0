"""Verify both provider partitions of an existing ICT3 history archive offline."""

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
DUKAS_FIELDS = ("time_epoch", "timestamp_ms", "time_utc", "open", "high", "low", "close")
MONTH_PATH = re.compile(r"(\d{4})/(0[1-9]|1[0-2])/(MT5|Dukascopy)/([A-Z0-9]+)_(D1|H4|H1|M15)\.csv")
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
    dukas = entry["source"] == "Dukascopy"
    if tuple(reader.fieldnames or ()) != (DUKAS_FIELDS if dukas else CSV_FIELDS):
        raise ValueError("unexpected provider column layout")

    epochs = []
    for row in reader:
        line = reader.line_num
        try:
            if None in row or None in row.values():
                raise ValueError("unexpected field count")
            epoch = int(row["time_epoch" if dukas else "time_mt5_epoch"])
            clock = row["time_utc" if dukas else "time_mt5_clock"]
            if dukas and int(row["timestamp_ms"]) != epoch * 1000:
                raise ValueError("millisecond timestamp mismatch")
            if clock != broker_time(epoch) + ("Z" if dukas else "") or clock[:7] != month or epoch % period:
                raise ValueError("timestamp, partition month or timeframe grid mismatch")
            if epochs and epoch <= epochs[-1]:
                raise ValueError("duplicate or out-of-order candle")
            opened, high, low, closed = (float(row[k]) for k in ("open", "high", "low", "close"))
            if (not all(math.isfinite(x) and x > 0 for x in (opened, high, low, closed))
                    or not low <= min(opened, closed) <= max(opened, closed) <= high):
                raise ValueError("invalid OHLC")
            if not dukas and any(int(row[k]) < 0 for k in ("tick_volume", "spread", "real_volume")):
                raise ValueError("negative volume or spread")
        except (ValueError, OverflowError, OSError) as exc:
            raise ValueError(f"row {line}: {exc}") from exc
        epochs.append(epoch)

    if not epochs:
        raise ValueError("empty partition")
    return epochs, len(data)


def series_stats(epochs, period, source="MT5"):
    suffix = "Z" if source == "Dukascopy" else ""
    gaps = [(prev, curr) for prev, curr in zip(epochs, epochs[1:]) if curr - prev > period]
    return {
        "rows": len(epochs),
        "duplicates": len(epochs) - len(set(epochs)),
        "invalid_ohlc_rows": 0,
        "first_timestamp": broker_time(epochs[0]) + suffix,
        "last_timestamp": broker_time(epochs[-1]) + suffix,
        "gaps_over_one_bar": len(gaps),
        "largest_gap_seconds": max((end - start for start, end in zip(epochs, epochs[1:])), default=0),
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

    created_at = None
    try:
        created_at = datetime.fromisoformat(manifest["created_at_utc"].replace("Z", "+00:00"))
        if created_at.tzinfo is None or created_at.utcoffset().total_seconds() != 0:
            raise ValueError("manifest creation time is not UTC")
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise ValueError(f"invalid created_at_utc: {exc}") from exc

    parts = {}
    totals = {}
    issues = []
    rows_by_series = defaultdict(list)
    excluded_partitions = Counter()
    for entry in manifest["coverage"]:
        key = entry["source"], entry["symbol"], entry["timeframe"]
        path = entry.get("path")
        if key[0] not in {"MT5", "Dukascopy"} or key[2] not in PERIODS:
            issues.append(f"{key}: unsupported provider or timeframe")
            continue
        if key[0] == "Dukascopy":
            approved = manifest["universe"]["fallbacks"].get(key[1], {})
            if (approved.get("instrument") != entry.get("instrument")
                    or entry.get("timestamp_basis") != "UTC"):
                issues.append(f"{key}: invalid Dukascopy attribution or timestamp basis")
        if not path:
            if key in totals or entry.get("partition") != "TOTAL":
                issues.append(f"{key}: duplicate or invalid TOTAL entry")
            else:
                totals[key] = entry
            continue
        match = MONTH_PATH.fullmatch(path)
        if not match or match.groups()[2:] != key or path in parts:
            issues.append(f"{path}: duplicate path or invalid provider partition path")
            continue
        parts[path] = entry

    present = {p.relative_to(root).as_posix() for p in root.glob("*/*/*/*.csv")}
    for path in sorted(present - parts.keys()):
        issues.append(f"{path}: file absent from manifest")

    matched = 0
    byte_count = 0
    rows_by_timeframe = Counter()
    open_candles = []
    for path, entry in sorted(parts.items()):
        source, symbol, tf = entry["source"], entry["symbol"], entry["timeframe"]
        try:
            epochs, size = partition_stats(root, path, entry, path[:7].replace("/", "-"),
                                           PERIODS[tf])
            stats, _ = series_stats(epochs, PERIODS[tf], source)
            differences = summary_differences(entry, stats)
            if differences:
                raise ValueError("manifest differs in " + ", ".join(differences))
        except (KeyError, ValueError, OSError, csv.Error) as exc:
            issues.append(f"{path}: {exc}")
            continue
        matched += 1
        byte_count += size
        rows_by_timeframe[tf] += len(epochs)
        rows_by_series[source, symbol, tf].extend(epochs)
        if source == "Dukascopy" and epochs[-1] + PERIODS[tf] > created_at.timestamp():
            open_candles.append({
                "source": source, "symbol": symbol, "timeframe": tf,
                "last_candle_open_utc": broker_time(epochs[-1]) + "Z",
                "expected_close_utc": broker_time(epochs[-1] + PERIODS[tf]) + "Z",
                "manifest_created_at_utc": created_at.isoformat().replace("+00:00", "Z"),
            })

    series = []
    long_gaps = []
    for source, symbol, tf in sorted(rows_by_series.keys() | totals.keys()):
        key = source, symbol, tf
        epochs = rows_by_series[key]
        if not epochs or key not in totals:
            issues.append(f"{symbol}/{tf}: missing matching partitions or TOTAL")
            continue
        if any(current <= previous for previous, current in zip(epochs, epochs[1:])):
            issues.append(f"{symbol}/{tf}: duplicate or out-of-order timestamps between months")
            continue
        stats, gaps = series_stats(epochs, PERIODS[tf], source)
        differences = summary_differences(totals[key], stats)
        if differences:
            issues.append(f"{symbol}/{tf}: TOTAL differs in " + ", ".join(differences))
        series.append({"source": source, "symbol": symbol, "timeframe": tf, **stats})
        for start, end in gaps:
            if end - start > WEEK_SECONDS:
                long_gaps.append({
                    "source": source, "symbol": symbol, "timeframe": tf,
                    "before_timestamp": broker_time(start) + ("Z" if source == "Dukascopy" else ""),
                    "after_timestamp": broker_time(end) + ("Z" if source == "Dukascopy" else ""),
                    "seconds": end - start,
                })

    symbols = sorted({item["symbol"] for item in series})
    mt5_symbols = {item["symbol"] for item in series if item["source"] == "MT5"}
    dukascopy_symbols = {item["symbol"] for item in series if item["source"] == "Dukascopy"}
    universe = manifest["universe"]
    declared_mt5_symbols = universe["mt5_symbols"]
    catalog_symbols = universe["catalog_symbols"]
    fallback_symbols = set(universe["fallbacks"])
    if len(mt5_symbols) != declared_mt5_symbols:
        issues.append("MT5 symbol inventory differs from the declared universe")
    if dukascopy_symbols != fallback_symbols:
        issues.append("Dukascopy symbols differ from the approved fallback inventory")
    if (not parts or len(symbols) != catalog_symbols
            or len(series) != catalog_symbols * len(PERIODS)):
        issues.append("MT5 partition/series inventory differs from the declared universe")
    # File integrity cannot establish complete broker session coverage.
    coverage = ("UNVERIFIED" if issues else
                "PARTIAL" if long_gaps or len(symbols) < catalog_symbols else "UNVERIFIED")
    return {
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "manifest_created_at_utc": manifest["created_at_utc"],
        "integrity": "FAIL" if issues else "PASS",
        "coverage": coverage,
        "replay_utc_eligibility": "INELIGIBLE" if open_candles else "UNVERIFIED",
        "closed_candle_eligibility_by_provider": {
            "MT5": "UNVERIFIED_BROKER_OFFSET_AND_SESSION_CALENDAR",
            "Dukascopy": "INELIGIBLE_OPEN_CANDLES" if open_candles else
            ("VERIFIED_AGAINST_MANIFEST_TIME" if dukascopy_symbols else "NOT_PRESENT"),
        },
        "session_calendar_validation": "UNVERIFIED_NO_VERSIONED_PROVIDER_CALENDAR",
        "open_candles_at_manifest_creation": open_candles,
        "reasons_replay_utc_unverified": [
            "Time keys are raw broker wall-clock values. An independently verified "
            "offset history and broker session calendar are required.",
            "File integrity and declared broker metadata do not authenticate the originating account.",
            "The archive has no versioned provider session calendar; gap counts are raw time deltas.",
            *( ["At least one Dukascopy candle had not closed by manifest creation time."] if open_candles else [] ),
        ],
        "declared_mt5_server": manifest["sources"]["MT5"]["server"],
        "catalog_symbols": catalog_symbols,
        "symbols": symbols,
        "provider_series": dict(Counter(item["source"] for item in series)),
        "provider_rows": {provider: sum(x["rows"] for x in series if x["source"] == provider) for provider in ("MT5", "Dukascopy")},
        "provider_utc_status": {
            "MT5": "UNVERIFIED_OFFSET_HISTORY",
            "Dukascopy": "DECLARED_UTC_REPRESENTATION_CHECKED_SOURCE_UNAUTHENTICATED",
        },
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
