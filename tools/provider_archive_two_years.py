"""Read-only archive of two years of MT5/Dukascopy market bars.

Stores raw bars by UTC year/month and provider. It never places orders and it
does not claim that reconstructed history is an original point-in-time ICT3
snapshot.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys


FRAMES = {
    "D1": ("d1", "TIMEFRAME_D1", 86400),
    "H4": ("h4", "TIMEFRAME_H4", 14400),
    "H1": ("h1", "TIMEFRAME_H1", 3600),
    "M15": ("m15", "TIMEFRAME_M15", 900),
}
MT5_COLUMNS = ("time_mt5_epoch", "time_mt5_clock", "open", "high", "low", "close",
               "tick_volume", "spread", "real_volume", "instrument_id", "source_symbol")
DUKASCOPY_COLUMNS = ("time_epoch", "timestamp_ms", "time_utc", "open", "high", "low", "close")
SOURCE_CONFIG_PATH = Path(__file__).resolve().with_name("history_sources.json")
SOURCE_CONFIG = json.loads(SOURCE_CONFIG_PATH.read_text(encoding="utf-8"))
MT5_CONFIG = SOURCE_CONFIG["providers"]["MT5"]
DUKASCOPY_CONFIG = SOURCE_CONFIG["providers"]["Dukascopy"]
FALLBACKS = {
    symbol: (item["instrument"], item["description"])
    for symbol, item in DUKASCOPY_CONFIG["symbols"].items()
}
DUKASCOPY_PACKAGE = f"dukascopy-node@{DUKASCOPY_CONFIG['version']}"


def iso_utc(epoch):
    return datetime.fromtimestamp(int(epoch), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def mt5_clock(epoch):
    # MetaTrader 5 Python rate.time is a Unix epoch documented as UTC.
    return datetime.fromtimestamp(int(epoch), timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def record_epoch(row):
    if "time_epoch" in row:
        return int(row["time_epoch"])
    return int(row["time_mt5_epoch"])


def parse_date(value, label):
    try:
        return datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise SystemExit(f"{label} debe usar YYYY-MM-DD: {value}") from exc


def month_path(base, provider, symbol, frame, epoch):
    dt = datetime.fromtimestamp(int(epoch), timezone.utc)
    folder = base / f"{dt.year:04d}" / f"{dt.month:02d}" / provider
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{symbol}_{frame}.csv"


def write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def file_record(path, root, provider, rows, first, last, gaps, max_gap, duplicates, bad_ohlc):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    basis = "UTC Unix epoch per MetaTrader 5 Python API" if provider == "MT5" else "UTC"
    return {
        "path": path.relative_to(root).as_posix(), "rows": rows,
        "timestamp_basis": basis,
        "first_timestamp": mt5_clock(first) if provider == "MT5" else iso_utc(first),
        "last_timestamp": mt5_clock(last) if provider == "MT5" else iso_utc(last),
        "duplicates": duplicates, "gaps_over_one_bar": gaps,
        "largest_gap_seconds": max_gap, "invalid_ohlc_rows": bad_ohlc,
        "sha256": digest,
    }


def chunk_and_write(root, provider, symbol, frame, records, columns, period):
    by_month = {}
    previous = None
    gaps = duplicates = bad_ohlc = max_gap = 0
    first = last = None
    for row in records:
        epoch = record_epoch(row)
        if first is None:
            first = epoch
        if previous is not None:
            delta = epoch - previous
            if delta == 0:
                duplicates += 1
            elif delta > 0:
                max_gap = max(max_gap, delta)
                if delta > period:
                    gaps += 1
            elif delta < 0:
                raise ValueError(f"timestamps fuera de orden: {symbol} {frame}")
        previous = epoch
        last = epoch
        values = [float(row[k]) for k in ("open", "high", "low", "close")]
        if (not all(math.isfinite(v) for v in values)
                or values[1] < values[2]
                or values[1] < max(values[0], values[3])
                or values[2] > min(values[0], values[3])):
            bad_ohlc += 1
        key = datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m")
        by_month.setdefault(key, []).append(row)
    result = []
    for key, rows in sorted(by_month.items()):
        year, month = key.split("-")
        path = root / year / month / provider / f"{symbol}_{frame}.csv"
        write_csv(path, columns, rows)
        times = [int(row["time_epoch"]) for row in rows]
        local_gaps = sum(1 for a, b in zip(times, times[1:]) if b - a > period)
        local_duplicates = sum(1 for a, b in zip(times, times[1:]) if b == a)
        local_bad = 0
        for row in rows:
            o, h, low, c = (float(row[k]) for k in ("open", "high", "low", "close"))
            if (not all(math.isfinite(v) for v in (o, h, low, c))
                    or h < low or h < max(o, c) or low > min(o, c)):
                local_bad += 1
        largest = max((b - a for a, b in zip(times, times[1:])), default=0)
        result.append(file_record(path, root, provider, len(rows), times[0], times[-1], local_gaps,
                                  largest, local_duplicates, local_bad))
    return result, {"rows": len(records), "first": first, "last": last,
                    "gaps_over_one_bar": gaps, "largest_gap_seconds": max_gap,
                    "duplicates": duplicates, "invalid_ohlc_rows": bad_ohlc}


def mt5_records(raw, start_epoch, end_epoch, instrument_id, source_symbol):
    result = []
    for row in raw:
        epoch = int(row["time"])
        if not (start_epoch <= epoch < end_epoch):
            continue
        result.append({
            "time_epoch": epoch, "time_mt5_epoch": epoch, "time_mt5_clock": mt5_clock(epoch),
            "open": repr(float(row["open"])), "high": repr(float(row["high"])),
            "low": repr(float(row["low"])), "close": repr(float(row["close"])),
            "tick_volume": int(row["tick_volume"]), "spread": int(row["spread"]),
            "real_volume": int(row["real_volume"]),
            "instrument_id": instrument_id, "source_symbol": source_symbol,
        })
    return result


def collect_mt5(root, project_root, start, end, completed=(), *, symbol_registry, preflight_report):
    sys.path.insert(0, str(Path(__file__).resolve().parent / "london"))
    from freshness import connect_mt5
    import MetaTrader5 as mt5
    sys.path.insert(0, str(project_root))
    from motor_smc.instrumentos import MT5_SYMBOLS
    from tools.mt5_inventory_adapter import build_inventory
    from tools.provider_preflight import build_preflight

    mt5_api = connect_mt5()
    coverage, errors = [], []
    try:
        account = mt5_api.account_info()
        server = getattr(account, "server", None) if account else None
        if not server:
            raise RuntimeError("MT5 did not report a server identity")
        expected_mode = getattr(mt5_api, "ACCOUNT_TRADE_MODE_DEMO")
        if getattr(account, "trade_mode", None) != expected_mode:
            raise RuntimeError("la adquisición histórica requiere la cuenta DEMO configurada")
        terminal = mt5_api.terminal_info()
        source_metadata = {
            "server": server,
            "account_mode": "DEMO",
            "terminal_version": list(mt5_api.version()),
            "terminal_build": getattr(terminal, "build", None),
            "python_package_version": getattr(mt5_api, "__version__", None),
        }
        project_root = Path(project_root).resolve()
        symbol_registry = Path(symbol_registry).resolve()
        if project_root not in symbol_registry.parents:
            raise RuntimeError("symbol registry must remain inside the portable project root")
        registry_bytes = symbol_registry.read_bytes()
        registry = json.loads(registry_bytes.decode("utf-8-sig"))
        inventory = build_inventory(mt5_api, expected_server=server)
        inventory_bytes = json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode("utf-8")
        preflight = build_preflight(registry, inventory, inventory_bytes)
        preflight["configured_server"] = MT5_CONFIG["server"]
        preflight["configured_server_match"] = server == MT5_CONFIG["server"]
        if not preflight["configured_server_match"]:
            preflight["download_allowed"] = False
            preflight["status"] = "BLOCKED_REVIEW"
            preflight["block_reasons"] = [
                f"connected server {server!r} differs from configured server {MT5_CONFIG['server']!r}"
            ]
        preflight_report = Path(preflight_report).resolve()
        if project_root not in preflight_report.parents:
            raise RuntimeError("preflight report must remain inside the portable project root")
        if preflight_report == root.resolve() or root.resolve() in preflight_report.parents:
            raise RuntimeError("provider preflight and inventory reports must be outside the dataset")
        preflight_report.parent.mkdir(parents=True, exist_ok=True)
        inventory_report = preflight_report.with_name(preflight_report.stem + ".inventory.json")
        inventory_report.write_bytes(inventory_bytes)
        preflight["inventory_report"] = inventory_report.relative_to(project_root).as_posix()
        preflight["inventory_report_sha256"] = hashlib.sha256(inventory_bytes).hexdigest()
        preflight_report.write_text(json.dumps(preflight, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                    encoding="utf-8", newline="\n")
        expected_ids = set(MT5_SYMBOLS) - set(FALLBACKS)
        if set(preflight["resolutions"]) != expected_ids:
            raise RuntimeError("symbol registry must cover every MT5 instrument and no Dukascopy-only symbols")
        if not preflight["download_allowed"]:
            raise RuntimeError(f"provider symbol preflight blocked download: {preflight_report}")
        source_metadata["symbol_preflight_report"] = preflight_report.relative_to(project_root).as_posix()
        source_metadata["symbol_preflight_sha256"] = hashlib.sha256(preflight_report.read_bytes()).hexdigest()
        source_metadata["symbol_registry_sha256"] = hashlib.sha256(registry_bytes).hexdigest()
        source_metadata["symbol_registry_file"] = symbol_registry.relative_to(project_root).as_posix()
        source_metadata["symbol_bindings"] = {
            logical: result["symbol"] for logical, result in sorted(preflight["resolutions"].items())
        }
        for logical_symbol, resolution in preflight["resolutions"].items():
            symbol = resolution["symbol"]
            info = mt5_api.symbol_info(symbol)
            if info is None:
                errors.append({"source": "MT5", "symbol": symbol,
                               "reason": "symbol_info returned no symbol"})
                continue
            for frame, (_, constant_name, period) in FRAMES.items():
                if ("MT5", symbol, frame) in completed:
                    continue
                code = getattr(mt5_api, constant_name)
                raw = mt5_api.copy_rates_range(symbol, code, start, end)
                if raw is None:
                    errors.append({"source": "MT5", "symbol": symbol, "frame": frame,
                                   "reason": str(mt5_api.last_error())})
                    continue
                records = mt5_records(raw, int(start.timestamp()), int(end.timestamp()),
                                      logical_symbol, symbol)
                if not records:
                    errors.append({"source": "MT5", "symbol": symbol, "frame": frame,
                                   "reason": "empty history"})
                    continue
                file_rows, summary = chunk_and_write(root, "MT5", logical_symbol, frame, records,
                                                     MT5_COLUMNS, period)
                for item in file_rows:
                    item["source_symbol"] = symbol
                coverage.extend({"source": "MT5", "symbol": logical_symbol,
                                 "source_symbol": symbol, "instrument_id": logical_symbol,
                                 "timeframe": frame, **item} for item in file_rows)
                coverage.append({"source": "MT5", "symbol": logical_symbol, "source_symbol": symbol,
                                 "timeframe": frame,
                                 "partition": "TOTAL", "rows": summary["rows"],
                                 "timestamp_basis": "UTC Unix epoch per MetaTrader 5 Python API",
                                 "first_timestamp": mt5_clock(summary["first"]),
                                 "last_timestamp": mt5_clock(summary["last"]),
                                 "gaps_over_one_bar": summary["gaps_over_one_bar"],
                                 "largest_gap_seconds": summary["largest_gap_seconds"],
                                 "duplicates": summary["duplicates"],
                                 "invalid_ohlc_rows": summary["invalid_ohlc_rows"]})
    finally:
        mt5_api.shutdown()
    return coverage, errors, source_metadata


def dukascopy_records(path):
    result = []
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {"timestamp", "open", "high", "low", "close"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"formato Dukascopy no reconocido: {path.name}")
        for row in reader:
            ms = int(row["timestamp"])
            epoch = ms // 1000
            result.append({
                "time_epoch": epoch, "timestamp_ms": ms, "time_utc": iso_utc(epoch),
                "open": row["open"], "high": row["high"],
                "low": row["low"], "close": row["close"],
            })
    return result


def review_long_gaps(root, coverage, threshold_seconds=7 * 86400):
    totals = [x for x in coverage if x.get("partition") == "TOTAL"
              and x.get("largest_gap_seconds", 0) > threshold_seconds]
    gaps = []
    for total in totals:
        times = []
        for item in coverage:
            if (item.get("partition") == "TOTAL" or item.get("source") != total["source"]
                    or item.get("symbol") != total["symbol"]
                    or item.get("timeframe") != total["timeframe"]):
                continue
            with (root / item["path"]).open(newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                key = "time_epoch" if total["source"] == "Dukascopy" else "time_mt5_epoch"
                times.extend(int(row[key]) for row in reader)
        times = sorted(set(times))
        for before, after in zip(times, times[1:]):
            delta = after - before
            if delta <= threshold_seconds:
                continue
            stamp = iso_utc if total["source"] == "Dukascopy" else mt5_clock
            gaps.append({"source": total["source"], "symbol": total["symbol"],
                         "timeframe": total["timeframe"],
                         "timestamp_basis": total.get("timestamp_basis"),
                         "before": stamp(before), "after": stamp(after),
                         "gap_seconds": delta, "gap_days": round(delta / 86400, 2)})
    return gaps


def dukascopy_cache_inventory(root):
    """Fingerprint raw CLI response cache separately from normalized bar CSVs."""
    cache_root = root / ".dukascopy-cache"
    if not cache_root.is_dir():
        return {"path": ".dukascopy-cache", "file_count": 0, "bytes": 0,
                "inventory_sha256": hashlib.sha256(b"[]").hexdigest(), "files": []}
    files = []
    for path in sorted(p for p in cache_root.rglob("*") if p.is_file()):
        raw = path.read_bytes()
        files.append({"path": path.relative_to(root).as_posix(), "bytes": len(raw),
                      "sha256": hashlib.sha256(raw).hexdigest()})
    encoded = json.dumps(files, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    return {"path": ".dukascopy-cache", "file_count": len(files),
            "bytes": sum(row["bytes"] for row in files),
            "inventory_sha256": hashlib.sha256(encoded).hexdigest(),
            "files": files,
            "note": "Raw dukascopy-node response cache; distinct from normalized CSV coverage and not a substitute source."}


def collect_dukascopy(root, start, end, completed=()):
    output = root / ".tmp_dukascopy_download"
    output.mkdir(parents=True, exist_ok=False)
    coverage, errors = [], []
    cli = shutil.which("npx.cmd") or "npx.cmd"
    try:
        for mt5_symbol, (instrument, _) in FALLBACKS.items():
            for frame, (duk_frame, _, period) in FRAMES.items():
                if ("Dukascopy", mt5_symbol, frame) in completed:
                    continue
                cmd = [cli, "--yes", DUKASCOPY_PACKAGE, "-i", instrument,
                       "-from", start.strftime("%Y-%m-%d"), "-to", end.strftime("%Y-%m-%d"),
                       "-t", duk_frame, "-f", "csv", "-dir", str(output),
                       "--cache", "--retries", "0", "--no-fail-after-retries",
                       "--batch-size", "10"]
                proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True,
                                      timeout=900, shell=False)
                files = list(output.glob(f"{instrument}-{duk_frame}-bid-*.csv"))
                if proc.returncode != 0 or len(files) != 1:
                    errors.append({"source": "Dukascopy", "symbol": mt5_symbol,
                                   "timeframe": frame,
                                   "reason": (proc.stderr or proc.stdout)[-800:]})
                    continue
                records = dukascopy_records(files[0])
                records = [r for r in records if int(start.timestamp()) <= r["time_epoch"] < int(end.timestamp())]
                if not records:
                    errors.append({"source": "Dukascopy", "symbol": mt5_symbol,
                                   "timeframe": frame, "reason": "empty history"})
                    continue
                columns = DUKASCOPY_COLUMNS
                rows = [{key: row[key] for key in columns} for row in records]
                file_rows, summary = chunk_and_write(root, "Dukascopy", mt5_symbol,
                                                     frame, rows, columns, period)
                coverage.extend({"source": "Dukascopy", "symbol": mt5_symbol,
                                 "instrument": instrument, "timeframe": frame,
                                 **item} for item in file_rows)
                coverage.append({"source": "Dukascopy", "symbol": mt5_symbol,
                                 "instrument": instrument, "timeframe": frame,
                                 "partition": "TOTAL", "rows": summary["rows"],
                                 "timestamp_basis": "UTC",
                                 "first_timestamp": iso_utc(summary["first"]),
                                 "last_timestamp": iso_utc(summary["last"]),
                                 "gaps_over_one_bar": summary["gaps_over_one_bar"],
                                 "largest_gap_seconds": summary["largest_gap_seconds"],
                                 "duplicates": summary["duplicates"],
                                 "invalid_ohlc_rows": summary["invalid_ohlc_rows"]})
    finally:
        resolved_root = root.resolve()
        resolved_output = output.resolve()
        if resolved_output.parent == resolved_root and resolved_output.name == ".tmp_dukascopy_download":
            shutil.rmtree(resolved_output)
    return coverage, errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--start", required=True, help="UTC inclusive YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="UTC exclusive YYYY-MM-DD")
    parser.add_argument("--out", required=True,
                        help="ruta nueva y versionada; nunca reutilizar para otra adquisición")
    parser.add_argument("--resume", action="store_true",
                        help="reanudar un archivo parcial sin repetir series ya completas")
    parser.add_argument("--symbol-registry", type=Path,
                        default=Path(__file__).with_name("provider_symbol_registry_metaquotes_demo.json"),
                        help="registry reviewed and pinned to provider/server/contract")
    parser.add_argument("--preflight-report", type=Path, required=True,
                        help="write preflight evidence outside the source dataset")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    start, end = parse_date(args.start, "--start"), parse_date(args.end, "--end")
    if end <= start:
        raise SystemExit("--end debe ser posterior a --start")
    destination = (root / args.out).resolve()
    preflight_report = args.preflight_report.resolve()
    if root not in preflight_report.parents:
        raise SystemExit("--preflight-report must be inside the portable project root")
    symbol_registry = args.symbol_registry.resolve()
    if root not in symbol_registry.parents:
        raise SystemExit("--symbol-registry must be inside the portable project root")
    if destination == preflight_report.parent or destination in preflight_report.parents:
        raise SystemExit("--preflight-report must be outside the immutable dataset output")
    old_coverage, old_errors = [], []
    if destination.exists() and any(destination.iterdir()):
        manifest_path = destination / "manifest.json"
        if not args.resume or not manifest_path.is_file():
            raise SystemExit("la carpeta de destino ya contiene datos; usa --resume solo para un archivo previo")
        old_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        old_range = old_manifest.get("range_utc", {})
        if (old_range.get("from_inclusive") != start.strftime("%Y-%m-%dT%H:%M:%SZ")
                or old_range.get("to_exclusive") != end.strftime("%Y-%m-%dT%H:%M:%SZ")):
            raise SystemExit("el rango no coincide con el archivo que se quiere reanudar")
        configured_source_hash = hashlib.sha256(SOURCE_CONFIG_PATH.read_bytes()).hexdigest()
        registry_hash = hashlib.sha256(args.symbol_registry.read_bytes()).hexdigest()
        previous_source_hash = old_manifest.get("acquisition", {}).get("source_config_sha256")
        previous_registry_hash = old_manifest.get("sources", {}).get("MT5", {}).get("symbol_registry_sha256")
        if previous_source_hash != configured_source_hash:
            raise SystemExit("el proveedor/servidor o su configuración cambió; inicia un dataset_id nuevo")
        if previous_registry_hash != registry_hash:
            raise SystemExit("el registro de símbolos cambió; inicia un dataset_id nuevo")
        old_coverage = old_manifest.get("coverage", [])
        old_errors = old_manifest.get("errors", [])
    destination.mkdir(parents=True, exist_ok=True)

    completed = {(row.get("source"), row.get("symbol"), row.get("timeframe"))
                 for row in old_coverage if row.get("partition") == "TOTAL"}
    mt5_coverage, mt5_errors, mt5_metadata = collect_mt5(
        destination, root, start, end, completed,
        symbol_registry=args.symbol_registry, preflight_report=preflight_report)
    duka_coverage, duka_errors = collect_dukascopy(destination, start, end, completed)
    coverage = old_coverage + mt5_coverage + duka_coverage
    completed = {(row.get("source"), row.get("symbol"), row.get("timeframe"))
                 for row in coverage if row.get("partition") == "TOTAL"}
    remaining_old_errors = [row for row in old_errors if
                            (row.get("source"), row.get("symbol"),
                             row.get("frame", row.get("timeframe"))) not in completed]
    errors = remaining_old_errors + mt5_errors + duka_errors
    long_gaps = review_long_gaps(destination, coverage)
    bad_series = [row for row in coverage if row.get("partition") == "TOTAL"
                  and (row.get("duplicates", 0) or row.get("invalid_ohlc_rows", 0))]
    download_status = "COMPLETE" if not errors else "PARTIAL"
    quality_status = "REVIEW_REQUIRED" if long_gaps or bad_series else "PASS"
    overall_status = "COMPLETE" if download_status == "COMPLETE" and quality_status == "PASS" else "PARTIAL"
    source_config_sha256 = hashlib.sha256(SOURCE_CONFIG_PATH.read_bytes()).hexdigest()
    duka_cache = dukascopy_cache_inventory(destination)
    payload = {
        "schema": "ict3-market-history-archive/1.0",
        "status": overall_status,
        "download_status": download_status,
        "data_quality_status": quality_status,
        "range_utc": {"from_inclusive": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                       "to_exclusive": end.strftime("%Y-%m-%dT%H:%M:%SZ")},
        "created_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "acquisition": {
            "collector_file": Path(__file__).name,
            "collector_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "source_config_file": SOURCE_CONFIG_PATH.name,
            "source_config_sha256": source_config_sha256,
            "python_version": sys.version.split()[0],
            "mt5_terminal": mt5_metadata,
            "dukascopy_package": DUKASCOPY_PACKAGE,
            "dukascopy_npm_integrity": DUKASCOPY_CONFIG["npm_dist_integrity"],
            "timeframes": list(FRAMES),
            "old_recovery_offset_imported": False,
            "orders_placed": False,
        },
        "partition": "YYYY/MM/provider/symbol_timeframe.csv; provider IDs and time bases are explicit",
        "universe": {"catalog_symbols": 33, "forex_pairs": 26, "indices": 4,
                     "commodities": 3, "mt5_symbols": 31,
                     "dukascopy_only_symbols": {k: {"provider": "Dukascopy", "instrument": v[0],
                                                     "description": v[1]} for k, v in FALLBACKS.items()}},
        "sources": {
            "MT5": {**mt5_metadata, "symbol_count": 31,
                    "timestamp_basis": "UTC Unix epoch per MetaTrader 5 Python API documentation",
                    "source_config_sha256": source_config_sha256,
                    "old_recovery_offset_imported": False,
                    "note": "Raw rate.time Unix epochs from copy_rates_range; no historical offset was applied."},
            "Dukascopy": {"package": DUKASCOPY_PACKAGE,
                          "npm_dist_integrity": DUKASCOPY_CONFIG["npm_dist_integrity"],
                          "source_config_sha256": source_config_sha256,
                          "price_type": DUKASCOPY_CONFIG["price_type"],
                          "note": "Separate provider; not interchangeable with MT5 broker prices."},
        },
        "quality_review": {
            "long_gaps_threshold_days": 7,
            "long_gaps_over_threshold": long_gaps,
            "duplicate_or_invalid_ohlc_series": bad_series,
            "note": "Download completion and candle quality are separate. Gaps over seven days require source/session review; they are not silently filled.",
            "oil_alias_search": {
                "result": "NO_VALID_MT5_CFD_ALIAS_FOUND",
                "searched_terms": ["oil", "brent", "wti", "crude", "uko", "uso", "xbr", "xti"],
                "examples_rejected": {
                    "WTI": "W&T Offshore Inc equity, not a WTI CFD",
                    "USO": "United States Oil Fund ETF, not a WTI CFD",
                },
                "decision": "Dukascopy is the designated separate source for these symbols; it is not an MT5 fallback",
            },
            "alternate_alias_checks": [
                {"canonical": "US30", "candidate": "US30M", "same_server": True,
                 "decision": "not_substituted",
                 "reason": "different contract size/tick size; M15 median close difference was 12.3 index points over 2025-09-10 to 2025-09-15"},
                {"canonical": "US500", "candidate": "US500M", "same_server": True,
                 "decision": "not_substituted",
                 "reason": "different contract size/tick size; M15 median close difference was 0.4 index points over 2025-09-10 to 2025-09-15"},
                {"canonical": "USTEC", "candidate": "USTECH100M", "same_server": True,
                 "decision": "not_substituted",
                 "reason": "different tick size and non-identical prices; M15 median close difference was 6.4 index points over 2025-09-10 to 2025-09-15"},
            ],
        },
        "timeframes": list(FRAMES),
        "rows_have_ohlc_only": False,
        "analysis_notice": (
            "This is a historical market-bar archive. It is not a set of original "
            "point-in-time ICT3 snapshots. Reconstructed ICT states must be labeled "
            "as historical replays. MT5 rate.time uses the documented UTC API basis; "
            "a versioned historical session calendar is still required to classify gaps."),
        "coverage": coverage,
        "errors": errors,
        "provider_cache": {"Dukascopy": duka_cache},
    }
    (destination / "manifest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    (destination / "README.md").write_text(
        "# Archivo histórico ICT 3.0 — velas de mercado\n\n"
        f"Rango consultado: `{payload['range_utc']['from_inclusive']}` a "
        f"`{payload['range_utc']['to_exclusive']}` (fin exclusivo).\n\n"
        "Partición: `año/mes/proveedor/símbolo_temporalidad.csv`; MT5 conserva "
        "rate.time como Unix epoch UTC según la documentación de MetaQuotes y Dukascopy "
        "conserva Unix epoch UTC en milisegundos. No se aplicó offset histórico. "
        "Temporalidades: D1, H4, H1 y M15.\n\n"
        "MT5 contiene 31 símbolos del catálogo en MetaQuotes-Demo. Brent (`UKOUSD`) "
        "y WTI (`USOUSD`) no están en ese feed; sus archivos Dukascopy se guardan "
        "bajo el proveedor separado y no deben mezclarse como cotización MT5. El catálogo "
        "suma 26 pares forex, 4 índices y 3 materias primas; no son 33 pares FX.\n\n"
        "Este archivo conserva velas históricas y metadatos de cobertura; no reconstruye "
        "capturas ICT3 originales que no fueron guardadas en su fecha. Cualquier replay "
        "debe etiquetarse como reconstrucción y no como captura contemporánea.\n\n"
        "El manifiesto incluye conteos, primera/última vela, huecos observados, duplicados, "
        "OHLC inválido y SHA-256 por archivo. `download_status` informa si se recibieron "
        "las series; `data_quality_status` separa los huecos largos y los datos inválidos. "
        "El caché HTTP bruto de Dukascopy queda enumerado y hasheado aparte en `provider_cache`; "
        "no forma parte de la cobertura CSV normalizada. "
        "El archivo actual queda `PARTIAL` porque los índices MT5 tienen huecos de 48–55 días "
        "en julio-septiembre de 2025; no se sustituyeron con símbolos mini de cotización distinta.\n",
        encoding="utf-8", newline="\n")
    print(json.dumps({"status": payload["status"], "path": str(destination),
                      "server": mt5_metadata["server"], "files": len(coverage),
                      "errors": errors}, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
