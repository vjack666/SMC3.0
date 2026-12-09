"""Capture a causal ICT 3.0 session, then publish only a canonical snapshot."""
import argparse
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

import export_london as exporter
import dukascopy_ict
import dukascopy_session
import freshness
import publish_london as publisher
import session_certification as certification
from session_schedule import SESSIONS
from provider_routing import DUKASCOPY, MT5, provider_symbols, routes as build_routes


def utc_now():
    return datetime.now(timezone.utc)


def _resolve_symbols(mt5, symbols, dukascopy_bars=None):
    allocation = build_routes(symbols)
    resolve_session_mt5_symbol = None
    if any(route.provider == MT5 for route in allocation.values()):
        from motor_smc.instrumentos import resolve_session_mt5_symbol

    rows = {}
    for symbol in symbols:
        route = allocation[symbol]
        if route.provider == DUKASCOPY:
            available = bool(dukascopy_bars and symbol in dukascopy_bars
                             and set(dukascopy_bars[symbol]) == set(exporter.PROFILE))
            rows[symbol] = {
                "status": "RESOLVED" if available else "UNAVAILABLE",
                "canonical_symbol": symbol,
                "provider": DUKASCOPY,
                "provider_instrument": route.provider_instrument,
                "broker_symbol": None,
                "reason": None if available else "DUKASCOPY_SESSION_DATA_UNAVAILABLE",
            }
            continue
        broker_symbol = resolve_session_mt5_symbol(mt5, symbol)
        resolved = broker_symbol is not None and mt5.symbol_select(broker_symbol, True)
        rows[symbol] = {
            "status": "RESOLVED" if resolved else "UNAVAILABLE",
            "canonical_symbol": symbol,
            "provider": MT5,
            "provider_instrument": route.provider_instrument,
            "broker_symbol": broker_symbol if resolved else None,
            "reason": None if resolved else "SYMBOL_MISSING_VERIFIED_BROKER_MAPPING",
        }
    return {"schema_version": "ict3-provider-symbol-resolution/1.0", "symbols": rows}


def _dukascopy_opening(session_bars, window, cutoff):
    if session_bars is None:
        return {"status": "MISSING", "bars": [], "reason": "DUKASCOPY_SESSION_DATA_UNAVAILABLE"}
    try:
        bars = session_bars.require_openings(certification.opening_seconds(window, cutoff))
        expected = list(certification.opening_seconds(window, cutoff))
        valid = (len(bars) == len(expected) and all(
            bar["finalized"] is True and bar["close_utc_epoch"] == opened + certification.PERIOD
            and certification._valid_prices(bar)
            for bar, opened in zip(bars, expected)))
        if not valid:
            raise ValueError("missing, open, duplicate or invalid M15 bar")
        return {"status": "VERIFIED", "bars": bars}
    except (KeyError, TypeError, ValueError) as exc:
        return {"status": "MISSING", "bars": [], "reason": type(exc).__name__}


def _find_history_archive(repo):
    candidates = sorted(Path(repo).glob("datasets/ict3_history_2y_*/manifest.json"))
    if len(candidates) > 1:
        raise RuntimeError("MULTIPLE_ICT3_HISTORY_ARCHIVES_FOUND")
    return candidates[0].parent.resolve() if candidates else None


def capture_evidence(engine, settings, symbols, window, day, cutoff, *, kind, offset_override,
                     dukascopy_bars=None, dukascopy_errors=None, history_archive_root=None):
    dukascopy_bars = dukascopy_bars or {}
    dukascopy_errors = dukascopy_errors or {}
    with engine.connection(settings):
        mt5 = engine.mt5
        resolution = _resolve_symbols(mt5, symbols, dukascopy_bars)
        broker_symbols = {
            symbol: row["broker_symbol"] for symbol, row in resolution["symbols"].items()
            if row.get("status") == "RESOLVED" and row.get("provider") == MT5
        }
        captured_at = int(utc_now().timestamp())
        report = freshness.build_report(
            mt5, cutoff, symbols, max_bars=5000, interpretation="compensate",
            clock_offset_override=offset_override,
            clock_source="ticks" if offset_override is None else "operator_override",
            timeframes=exporter.PROFILE, broker_symbols=broker_symbols,
        )
        duka_openings = {
            symbol: _dukascopy_opening(dukascopy_bars.get(symbol, {}).get("M15"), window, cutoff)
            for symbol in symbols if build_routes((symbol,))[symbol].provider == DUKASCOPY
        }
        for symbol, by_frame in dukascopy_bars.items():
            if history_archive_root is None:
                continue
            source = dukascopy_ict.source_from_archive(
                history_archive_root, symbol, by_frame, cutoff)
            report["results"][symbol] = {
                frame: freshness.classify_series(
                    [{"time": row[0], "open": row[1], "high": row[2], "low": row[3],
                      "close": row[4], "tick_volume": 0, "spread": 0, "real_volume": 0}
                     for row in source[2][frame]
                     if not (frame == "D1" and not by_frame["D1"].opened
                             and row[0] == cutoff // 86400 * 86400)],
                    period_seconds=dukascopy_session.FRAMES[frame][1], cutoff_epoch=cutoff,
                    broker_clock_offset_seconds=0, interpretation="compensate",
                    symbol=symbol, timeframe=frame,
                ) for frame in exporter.PROFILE
            }
        report["summary"] = {status: sum(
            1 for cells in report["results"].values() for cell in cells.values()
            if cell.get("freshness_status") == status
        ) for status in freshness.STATUSES}
        offset = report["broker_clock_offset_seconds"]
        allocation = build_routes(symbols)
        mt5_rows = {symbol: row for symbol, row in report.get("results", {}).items()}
        provider_report = {
            "schema_version": "ict3-provider-freshness/1.0",
            "session": window.name,
            "session_date": str(day),
            "cutoff_utc_epoch": cutoff,
            "providers": {
                MT5: {
                    "status": "MEASURED" if report.get("broker_clock", {}).get("source") == "max_last_tick_time"
                    else "UNVERIFIED",
                    "clock": report.get("broker_clock", {}),
                    "symbols": sorted(broker_symbols),
                },
                DUKASCOPY: {
                    "status": ("PARTIAL" if any(
                        symbol in dukascopy_bars and "D1" in dukascopy_bars[symbol]
                        and not dukascopy_bars[symbol]["D1"].opened
                        for symbol, route in allocation.items() if route.provider == DUKASCOPY
                    ) else "MEASURED" if all(
                        symbol in dukascopy_bars and set(dukascopy_bars[symbol]) == set(exporter.PROFILE)
                        for symbol, route in allocation.items() if route.provider == DUKASCOPY
                    ) else "PARTIAL" if dukascopy_bars else "NOT_CONFIGURED"),
                    "clock_offset_seconds": 0,
                    "timestamp_semantics": "UTC",
                    "daily_bar_mode": {
                        symbol: ("ARCHIVE_CLOSED_HISTORY_WITH_UTC_BOUNDARY"
                                 if "D1" in dukascopy_bars.get(symbol, {})
                                 and not dukascopy_bars[symbol]["D1"].opened else "LIVE_SESSION_BAR")
                        for symbol, route in allocation.items() if route.provider == DUKASCOPY
                    },
                    "symbols": sorted(symbol for symbol, route in allocation.items()
                                      if route.provider == DUKASCOPY),
                },
            },
            "symbols": {
                symbol: {
                    "provider": route.provider,
                    "provider_instrument": route.provider_instrument,
                    "clock_offset_seconds": offset if route.provider == MT5 else 0,
                    "status": ("MEASURED" if route.provider == MT5 and symbol in mt5_rows
                               else "VERIFIED" if route.provider == DUKASCOPY and symbol in dukascopy_bars
                               and duka_openings.get(symbol, {}).get("status") == "VERIFIED"
                               else "UNAVAILABLE"),
                    "freshness": report["results"].get(symbol),
                    "reason": (None if route.provider == MT5 and symbol in mt5_rows else
                               None if route.provider == DUKASCOPY and
                               duka_openings.get(symbol, {}).get("status") == "VERIFIED" else
                               (dukascopy_errors.get(symbol)
                                or duka_openings.get(symbol, {}).get("reason")
                                or "DUKASCOPY_SESSION_DATA_UNAVAILABLE")
                               if route.provider == DUKASCOPY else "MT5_SYMBOL_NOT_MEASURED"),
                }
                for symbol, route in allocation.items()
            },
        }
        opening = {
            "session": window.name, "session_date": str(day), "cutoff_epoch": cutoff,
            "symbols": {
                symbol: (certification.collect_opening(
                    mt5, broker_symbols.get(symbol), window, cutoff, offset, captured_at)
                    if allocation[symbol].provider == MT5 else duka_openings.get(
                        symbol, {"status": "MISSING", "bars": [],
                                 "reason": "DUKASCOPY_SESSION_DATA_UNAVAILABLE"}))
                for symbol in symbols
            },
        }
        followup = (
            freshness.measure_broker_clock(mt5, list(broker_symbols.values()))
            if offset_override is None else {}
        )
    return offset, {
        "capture.json": {
            "kind": kind, "captured_at_epoch": captured_at,
            "session": window.name, "session_date": str(day),
            "account_mode": "DEMO", "entry_authorized": False, "broker_clock_followup": followup,
        },
        "freshness_report.json": report,
        "opening_m15.json": opening,
        "symbol_resolution.json": resolution,
        "provider_report.json": provider_report,
    }


def run_session(repo, window, *, requested_day=None, recovery=False, no_publish=False,
                requested_symbols=None, offset_override=None, now_override=None,
                history_archive_root=None, session_fetcher=None):
    now = now_override or utc_now()
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now_override must be timezone-aware")
    today = window.market_date(now)
    day = requested_day or today
    cutoff = int(window.cutoff(day).timestamp())
    if not window.is_weekday(day):
        raise ValueError(f"fecha no hábil para {window.name}: {day}")
    if now < window.cutoff(day):
        raise ValueError(f"el corte de {window.name} aún no ha llegado")
    if day != today and not recovery:
        raise ValueError("usa --recovery para generar evidencia de una sesión anterior")

    if recovery:
        kind = certification.RECOVERY
    elif no_publish:
        kind = certification.LOCAL_ONLY
    else:
        kind = certification.LIVE
        if offset_override is not None or requested_symbols is not None:
            raise ValueError("usa --no-publish para indicar símbolos o un offset manual")
        if not window.is_due("capture", now):
            raise ValueError("fuera de la ventana de captura canónica")

    canonical = repo / certification.folder_for(window, day)
    if kind == certification.LIVE and canonical.exists():
        # Never regenerate a canonical folder in place. Only retry its exact bytes.
        return publisher.promote(repo, window, day)

    engine = exporter.load_engine(str(repo))
    settings = {**engine.config(), "ict3_demo_only": True}
    symbols = tuple(engine.MT5_SYMBOLS) if requested_symbols is None else requested_symbols
    allocation = build_routes(symbols)
    if kind == certification.LIVE and not certification.exact_catalog(symbols):
        raise ValueError("el motor no expone el catálogo exacto de 33 instrumentos")
    if not symbols or set(symbols) - set(engine.MT5_SYMBOLS):
        raise ValueError("la selección contiene instrumentos fuera del catálogo ICT3")
    duka_symbols = tuple(symbol for symbol, route in allocation.items() if route.provider == DUKASCOPY)
    archive_root = (Path(history_archive_root).resolve() if history_archive_root is not None
                    else _find_history_archive(repo))
    duka_bars, external_results, duka_errors = {}, {}, {}
    if duka_symbols and archive_root is not None:
        fetch = session_fetcher or dukascopy_session.fetch_day
        for symbol in duka_symbols:
            try:
                duka_bars[symbol] = {}
                for frame in exporter.PROFILE:
                    options = {"cutoff": cutoff}
                    if frame == "D1":
                        options["allow_empty"] = True
                    duka_bars[symbol][frame] = fetch(symbol, frame, day, **options)
                external_results[symbol] = dukascopy_ict.analyze_results(
                    engine, archive_root, symbol, duka_bars[symbol], cutoff)
            except Exception as exc:
                duka_bars.pop(symbol, None)
                external_results.pop(symbol, None)
                duka_errors[symbol] = exporter.sanitize_reason(exc)
    elif duka_symbols:
        duka_errors = {symbol: "DUKASCOPY_HISTORY_ARCHIVE_NOT_FOUND" for symbol in duka_symbols}
    offset, evidence = capture_evidence(
        engine, settings, symbols, window, day, cutoff, kind=kind, offset_override=offset_override,
        dukascopy_bars=duka_bars, dukascopy_errors=duka_errors,
        history_archive_root=archive_root,
    )
    resolution = evidence.get("symbol_resolution", {}).get("symbols", {})
    settings["ict3_broker_symbols"] = {
        symbol: row["broker_symbol"]
        for symbol, row in resolution.items()
        if row.get("status") == "RESOLVED" and row.get("provider") == MT5
    }
    provider_routes = {
        symbol: {
            "provider": route.provider,
            "provider_instrument": route.provider_instrument,
            "status": ("ROUTED" if route.provider == MT5 or symbol in external_results else "UNAVAILABLE"),
            "clock_offset_seconds": offset if route.provider == MT5 else 0,
            "reason": (None if route.provider == MT5 or symbol in external_results else
                       duka_errors.get(symbol, "DUKASCOPY_LIVE_ADAPTER_NOT_CONFIGURED")),
        }
        for symbol, route in allocation.items()
    }

    prefix = "local_recovery" if recovery else "local_diagnostic"
    diagnostic = canonical.with_name(f"{prefix}_{window.name}_{uuid4().hex}")
    bundle = exporter.build_bundle(
        engine, cutoff=cutoff, london_date=str(day), out_dir=diagnostic, symbols=symbols,
        broker_offset=offset, window=window, settings=settings,
        provider_routes=provider_routes,
        external_results=external_results,
        extra_files={path: exporter.json_bytes(data) for path, data in evidence.items()},
    )
    for path in ("validation.json", "data_quality.json"):
        evidence[path] = json.loads(bundle["files"][path])
    result = certification.assess(window, day, bundle["manifest"], evidence)
    if kind == certification.LIVE and result.get("promotable"):
        exporter.write_bundle(bundle)
        # Rename only a complete candidate. Diagnostics and recovery stay in their own folders.
        if canonical.exists():
            raise RuntimeError("otra ejecución ya creó la carpeta canónica")
        diagnostic.rename(canonical)
        return publisher.promote(repo, window, day)

    exporter.write_bundle(bundle)
    # The local report can explain canonical denial without asserting a remote certification.
    (diagnostic / "local_certification.json").write_bytes(exporter.json_bytes(result))
    return {
        **result, "snapshot_path": diagnostic.relative_to(repo).as_posix(), "advance_gpt": False,
        "capture_kind": kind, "structural_validation": bundle["validation"]["status"],
        "ok": kind != certification.LIVE and bundle["validation"]["ok"],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=os.environ.get("ICT3_ROOT"), required=not os.environ.get("ICT3_ROOT"))
    parser.add_argument("--session", choices=SESSIONS, default="london_0815")
    parser.add_argument("--date", type=date.fromisoformat, help="Fecha local de la sesión")
    parser.add_argument("--no-publish", action="store_true", help="Genera evidencia diagnóstica local")
    parser.add_argument("--recovery", action="store_true", help="Genera evidencia histórica de solo lectura y local")
    parser.add_argument("--symbols", help="Subconjunto diagnóstico separado por comas")
    parser.add_argument("--offset", type=int, help="Offset manual en segundos para diagnóstico o recuperación")
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    if not (repo / ".git").exists():
        parser.error("--repo debe apuntar a un repositorio Git")
    requested_symbols = tuple(x.strip() for x in args.symbols.split(",") if x.strip()) if args.symbols else None
    try:
        result = run_session(
            repo, SESSIONS[args.session], requested_day=args.date, recovery=args.recovery,
            no_publish=args.no_publish, requested_symbols=requested_symbols, offset_override=args.offset,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(json.dumps({"status": "CANONICAL_BLOCKED", "advance_gpt": False,
                          "error": exporter.sanitize_reason(exc)}, ensure_ascii=False), flush=True)
        return 2
    print(json.dumps(result, ensure_ascii=False), flush=True)
    return 0 if (result.get("advance_gpt") is True or result.get("ok") is True
                 or (result.get("status") == "CANONICAL_PARTIAL"
                     and result.get("technical_status") == "PASS")) else 2


if __name__ == "__main__":
    sys.exit(main())
