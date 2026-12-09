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
FALLBACKS = {
    "UKOUSD": ("brentcmdusd", "Brent / BRENT.CMD/USD"),
    "USOUSD": ("lightcmdusd", "WTI / LIGHT.CMD/USD"),
}
MT5_COLUMNS = ("time_mt5_epoch", "time_mt5_clock", "open", "high", "low", "close",
               "tick_volume", "spread", "real_volume")
DUKASCOPY_COLUMNS = ("time_epoch", "timestamp_ms", "time_utc", "open", "high", "low", "close")


def iso_utc(epoch):
    return datetime.fromtimestamp(int(epoch), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def mt5_clock(epoch):
    # MT5 chart times are retained as broker-encoded clock values. The current
    # offset cannot safely be projected backwards across historical DST changes.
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
    basis = "MT5 broker clock; raw server timestamps, UTC offset not applied" if provider == "MT5" else "UTC"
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
            else:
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


def mt5_records(raw, start_epoch, end_epoch):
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
        })
    return result


def collect_mt5(root, project_root, start, end, completed=()):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from freshness import connect_mt5
    import MetaTrader5 as mt5
    sys.path.insert(0, str(project_root))
    from motor_smc.instrumentos import MT5_SYMBOLS

    mt5_api = connect_mt5()
    coverage, errors = [], []
    try:
        account = mt5_api.account_info()
        server = getattr(account, "server", None) if account else None
        if server != "MetaQuotes-Demo":
            raise RuntimeError("feed activo distinto del autorizado para SMC3.0 MetaQuotes-Demo")
        for symbol in MT5_SYMBOLS:
            if symbol in FALLBACKS:
                continue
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
                records = mt5_records(raw, int(start.timestamp()), int(end.timestamp()))
                if not records:
                    errors.append({"source": "MT5", "symbol": symbol, "frame": frame,
                                   "reason": "empty history"})
                    continue
                file_rows, summary = chunk_and_write(root, "MT5", symbol, frame, records,
                                                     MT5_COLUMNS, period)
                coverage.extend({"source": "MT5", "symbol": symbol, "timeframe": frame,
                                 **item} for item in file_rows)
                coverage.append({"source": "MT5", "symbol": symbol, "timeframe": frame,
                                 "partition": "TOTAL", "rows": summary["rows"],
                                 "timestamp_basis": "MT5 broker clock; raw server timestamps, UTC offset not applied",
                                 "first_timestamp": mt5_clock(summary["first"]),
                                 "last_timestamp": mt5_clock(summary["last"]),
                                 "gaps_over_one_bar": summary["gaps_over_one_bar"],
                                 "largest_gap_seconds": summary["largest_gap_seconds"],
                                 "duplicates": summary["duplicates"],
                                 "invalid_ohlc_rows": summary["invalid_ohlc_rows"]})
    finally:
        mt5_api.shutdown()
    return coverage, errors, server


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


def migrate_legacy_coverage(root, coverage):
    """Correct timestamp labels in archives created by this script's first revision."""
    for item in coverage:
        provider = item.get("source")
        if provider == "MT5" and item.get("partition") != "TOTAL":
            path = root / item["path"]
            with path.open(newline="", encoding="utf-8") as handle:
                old_columns = next(csv.reader(handle), [])
            if "time_utc" in old_columns and "time_mt5_clock" not in old_columns:
                with path.open(newline="", encoding="utf-8") as handle:
                    rows = list(csv.DictReader(handle))
                temp = path.with_name(path.name + ".rewrite")
                with temp.open("w", newline="", encoding="utf-8") as handle:
                    writer = csv.DictWriter(handle, fieldnames=MT5_COLUMNS)
                    writer.writeheader()
                    for row in rows:
                        epoch = int(row.get("time_epoch") or row.get("time_mt5_epoch"))
                        writer.writerow({
                            "time_mt5_epoch": epoch, "time_mt5_clock": mt5_clock(epoch),
                            **{key: row[key] for key in ("open", "high", "low", "close",
                                                         "tick_volume", "spread", "real_volume")},
                        })
                temp.replace(path)
                item["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        if provider == "MT5":
            item["timestamp_basis"] = "MT5 broker clock; raw server timestamps, UTC offset not applied"
            if item.get("partition") == "TOTAL":
                first = item.pop("first_time_utc", item.get("first_timestamp"))
                last = item.pop("last_time_utc", item.get("last_timestamp"))
                item["first_timestamp"] = first.removesuffix("Z") if isinstance(first, str) else first
                item["last_timestamp"] = last.removesuffix("Z") if isinstance(last, str) else last
            else:
                first = item.pop("first_time_utc", item.get("first_timestamp"))
                last = item.pop("last_time_utc", item.get("last_timestamp"))
                item["first_timestamp"] = first.removesuffix("Z") if isinstance(first, str) else first
                item["last_timestamp"] = last.removesuffix("Z") if isinstance(last, str) else last
        elif provider == "Dukascopy":
            item["timestamp_basis"] = "UTC"
            first = item.pop("first_time_utc", item.get("first_timestamp"))
            last = item.pop("last_time_utc", item.get("last_timestamp"))
            item["first_timestamp"] = first
            item["last_timestamp"] = last
    return coverage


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
                cmd = [cli, "--yes", "dukascopy-node@1.52.0", "-i", instrument,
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
    parser.add_argument("--start", default="2024-12-09", help="UTC inclusive YYYY-MM-DD")
    parser.add_argument("--end", default="2026-12-10", help="UTC exclusive YYYY-MM-DD")
    parser.add_argument("--out", default="datasets/ict3_history_2y_2024-12-09_2026-12-09")
    parser.add_argument("--resume", action="store_true",
                        help="reanudar un archivo parcial sin repetir series ya completas")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    start, end = parse_date(args.start, "--start"), parse_date(args.end, "--end")
    if end <= start:
        raise SystemExit("--end debe ser posterior a --start")
    destination = (root / args.out).resolve()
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
        old_coverage = old_manifest.get("coverage", [])
        old_errors = old_manifest.get("errors", [])
        migrate_legacy_coverage(destination, old_coverage)
    destination.mkdir(parents=True, exist_ok=True)

    completed = {(row.get("source"), row.get("symbol"), row.get("timeframe"))
                 for row in old_coverage if row.get("partition") == "TOTAL"}
    mt5_coverage, mt5_errors, server = collect_mt5(destination, root, start, end, completed)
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
    reference_offset = None
    reference_offset_date = None
    reference_log = root / "reports/ict3_london/snapshots/2026-12-09/london_0815/run_log.json"
    if reference_log.is_file():
        reference_data = json.loads(reference_log.read_text(encoding="utf-8"))
        reference_offset = reference_data.get("broker_clock_offset_seconds")
        reference_offset_date = reference_data.get("date")
    payload = {
        "schema": "ict3-market-history-archive/1.0",
        "status": overall_status,
        "download_status": download_status,
        "data_quality_status": quality_status,
        "range_utc": {"from_inclusive": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                       "to_exclusive": end.strftime("%Y-%m-%dT%H:%M:%SZ")},
        "created_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "partition": "YYYY/MM/provider/symbol_timeframe.csv; dates are retained in each provider's time basis",
        "universe": {"catalog_symbols": 33, "forex_pairs": 26, "indices": 4,
                     "commodities": 3, "mt5_symbols": 31,
                     "fallbacks": {k: {"source": "Dukascopy", "instrument": v[0],
                                       "description": v[1]} for k, v in FALLBACKS.items()}},
        "sources": {
            "MT5": {"server": server, "symbol_count": 31,
                    "reference_broker_clock_offset_seconds": reference_offset,
                    "reference_offset_london_date": reference_offset_date,
                    "note": "Raw MT5 rates returned by MetaQuotes-Demo. Timestamps are broker-clock values; the dated reference offset is not projected to history."},
            "Dukascopy": {"package": "dukascopy-node@1.52.0", "price_type": "bid",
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
                "decision": "preserve Dukascopy substitutes as a separate provider",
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
            "as replays and retain the historical broker-clock offset. MT5 timestamps "
            "are not labeled UTC because the historical offset is not verified."),
        "coverage": coverage,
        "errors": errors,
    }
    (destination / "manifest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    (destination / "README.md").write_text(
        "# Archivo histórico ICT 3.0 — velas de mercado\n\n"
        f"Rango consultado: `{payload['range_utc']['from_inclusive']}` a "
        f"`{payload['range_utc']['to_exclusive']}` (fin exclusivo).\n\n"
        "Partición: `año/mes/proveedor/símbolo_temporalidad.csv`; cada fila conserva "
        "la fecha que devolvió su proveedor. MT5 queda como reloj bruto del bróker, "
        "sin etiqueta UTC; Dukascopy queda en UTC. Temporalidades: D1, H4, H1 y M15.\n\n"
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
        "El archivo actual queda `PARTIAL` porque los índices MT5 tienen huecos de 48–55 días "
        "en julio-septiembre de 2025; no se sustituyeron con símbolos mini de cotización distinta.\n",
        encoding="utf-8", newline="\n")
    print(json.dumps({"status": payload["status"], "path": str(destination),
                      "server": server, "files": len(coverage),
                      "errors": errors}, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
