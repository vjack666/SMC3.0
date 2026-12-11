"""Capture a causal ICT 3.0 session, then publish only a canonical snapshot."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from uuid import uuid4

import export_london as exporter
import freshness
import publish_london as publisher
import session_certification as certification
from session_schedule import SESSIONS
from provider_routing import DUKASCOPY, MT5, provider_symbols, routes as build_routes
import dukascopy_session as duka


def utc_now():
    return datetime.now(timezone.utc)


def _resolve_symbols(mt5, symbols):
    from motor_smc.instrumentos import resolve_session_mt5_contract

    allocation = build_routes(symbols)
    rows = {}
    for symbol in symbols:
        route = allocation[symbol]
        if route.provider == DUKASCOPY:
            rows[symbol] = {
                "status": "ROUTED",
                "canonical_symbol": symbol,
                "provider": DUKASCOPY,
                "provider_instrument": route.provider_instrument,
                "broker_symbol": None,
                "reason": None,
            }
            continue
        contract = resolve_session_mt5_contract(mt5, symbol)
        broker_symbol = contract.get("broker_symbol")
        resolved = (contract.get("status") == "RESOLVED" and broker_symbol is not None
                    and mt5.symbol_select(broker_symbol, True))
        rows[symbol] = {
            "status": "RESOLVED" if resolved else "UNAVAILABLE",
            "canonical_symbol": symbol,
            "provider": MT5,
            "provider_instrument": route.provider_instrument,
            "broker_symbol": broker_symbol if resolved else None,
            "digits": contract.get("digits") if resolved else None,
            "tick_size": contract.get("tick_size") if resolved else None,
            "match": contract.get("match") if resolved else None,
            "reason": (None if resolved else contract.get("reason")
                       or "SYMBOL_SELECT_FAILED: revise visibilidad y permisos del símbolo"),
        }
    return {"schema_version": "ict3-provider-symbol-resolution/1.0", "symbols": rows}


def _archive_root(repo):
    configured = os.environ.get("ICT3_DUKASCOPY_ARCHIVE")
    return Path(configured).resolve() if configured else (
        Path(repo) / "datasets" / "ict3_history_2y_2024-12-09_2026-12-09")


def _dukascope_snapshot(engine, symbol, window, day, cutoff, archive_root, capture_root):
    if engine.module is None or not callable(getattr(engine.module, "analyze_bars", None)):
        raise RuntimeError("pinned ICT engine does not expose analyze_bars for Dukascopy input")
    by_tf, evidence, merged_by_tf, prices = {}, {}, {}, []
    # Match the native MT5 reader: BAR_COUNT closed-history slots plus the
    # current evolving candle, which analyze_bars masks before analysis.
    history_limit = int(getattr(engine, "BAR_COUNT", 550) or 550) + 1
    def capture_frame(frame):
        merged, proof = duka.capture_series(
            archive_root, symbol, frame, day, cutoff, capture_dir=capture_root / symbol)
        return frame, merged, proof

    with ThreadPoolExecutor(max_workers=min(4, len(exporter.PROFILE))) as workers:
        captured_series = workers.map(capture_frame, exporter.PROFILE)
        for frame, merged, proof in captured_series:
            rows = tuple(tuple(row[:5]) for row in merged.opened)
            period = duka.FRAMES[frame][1]
            current_open = cutoff // period * period
            current_file = next((item for item in proof["live_files"]
                                 if item["utc_date"] == day.isoformat()), None)
            if current_file is None:
                raise RuntimeError(f"Dukascopy {frame} has no capture for the current UTC date")
            marker_needed = current_file["latest_open_epoch"] != current_open
            if marker_needed:
                # Never use an archive OHLC for the current interval: it may
                # contain values sampled after this session's causal cutoff.
                rows = tuple(row for row in rows if row[0] != current_open)
                if not rows or rows[-1][0] + period != current_open:
                    raise RuntimeError(f"Dukascopy {frame} has no immediately preceding closed candle")
                proof["engine_tail_marker"] = {
                    "open_epoch": current_open,
                    "prior_closed_open_epoch": rows[-1][0],
                    "source": "Dukascopy timeframe boundary",
                    "ohlc_consumed": False,
                }
                rows = (*rows, (current_open, 0, 0, 0, 0))
            rows = rows[-history_limit:]
            if len(rows) < 40:
                raise RuntimeError(f"insufficient Dukascopy {frame} warm-up bars for {symbol}")
            if rows[-1][0] > cutoff or rows[-1][0] - rows[-2][0] > period * 3:
                raise RuntimeError(f"Dukascopy {frame} feed is stale or gapped for {symbol}")
            forming = [row for row in merged.opened if row[0] <= cutoff and not row[5]]
            if marker_needed:
                forming = [(current_open, 0, 0, 0, 0, False)]
            if (len(forming) != 1 or forming[0][0] != rows[-1][0]
                    or rows[-1][0] + period <= cutoff):
                raise RuntimeError(f"Dukascopy {frame} current forming bar is not verified for {symbol}")
            by_tf[frame] = rows
            evidence[frame] = proof
            merged_by_tf[frame] = merged
            prices.append(proof["price_digits"])
    digits = max(prices)
    tick = 10 ** -digits
    source = (digits, tick, by_tf, ())
    results = {}
    for frame in exporter.PROFILE:
        result = engine.module.analyze_bars(symbol, frame, source, cutoff)
        result["time_basis"] = "UTC (Dukascopy)"
        results[frame] = result
    return results, evidence, merged_by_tf


def _dukascopy_capture_payload(engine, symbol, provider_instrument, session_capture_id,
                               cutoff, analyses, evidence, merged_by_tf):
    """Build one hashed OHLC capture from the exact merged provider series."""
    candles, raw_hashes, clock_frames, frame_quality = {}, {}, {}, {}
    digits = 0
    for frame in exporter.PROFILE:
        proof = evidence[frame]
        period = duka.FRAMES[frame][1]
        digits = max(digits, int(proof["price_digits"]))
        rows = []
        for opened, open_price, high, low, close, finalized in merged_by_tf[frame].opened:
            closed = int(opened) + period
            if not finalized or closed > int(cutoff):
                continue
            values = tuple(float(value) for value in (open_price, high, low, close))
            if (not all(map(lambda value: value == value and abs(value) != float("inf"), values))
                    or high < max(open_price, close) or low > min(open_price, close)
                    or high < low):
                raise ValueError(f"Dukascopy OHLC integrity failed for {symbol}/{frame}/{opened}")
            rows.append({"opened": int(opened), "closed": closed,
                         "open": values[0], "high": values[1],
                         "low": values[2], "close": values[3]})
        if not rows:
            raise ValueError(f"Dukascopy has no closed OHLC at cutoff for {symbol}/{frame}")
        expected_last = analyses[frame].get("last_closed_by_tf", {}).get(frame)
        if expected_last is None or rows[-1]["closed"] != int(expected_last):
            raise ValueError(f"Dukascopy analysis/OHLC cutoff mismatch for {symbol}/{frame}")
        candles[frame] = rows
        files = proof.get("live_files", [])
        raw_hashes[frame] = [{"utc_date": item.get("utc_date"), "sha256": item.get("sha256"),
                              "bytes": item.get("bytes")}
                             for item in files if item.get("sha256")]
        clock_frames[frame] = {
            "timestamp_semantics": "UTC", "clock_offset_seconds": 0,
            "cutoff_utc_epoch": int(cutoff),
            "archive_manifest_sha256": proof["archive_manifest_sha256"],
            "raw_sha256": [item["sha256"] for item in raw_hashes[frame]],
        }
        frame_quality[frame] = {
            "closed_bar_count": len(rows), "first_open": rows[0]["opened"],
            "last_close": rows[-1]["closed"],
            "ohlc_valid": True,
        }
    engine_revision = getattr(engine, "REVISION", "unknown")
    identity = {
        "provider": DUKASCOPY, "canonical_instrument": symbol,
        "provider_instrument": provider_instrument, "cutoff_utc_epoch": int(cutoff),
        "engine_revision": engine_revision,
        "archive_manifest_sha256_by_tf": {tf: evidence[tf]["archive_manifest_sha256"]
                                           for tf in exporter.PROFILE},
        "raw_sha256_by_tf": raw_hashes,
    }
    capture_id = hashlib.sha256(json.dumps(
        identity, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()[:32]
    capture = {
        "capture_id": capture_id,
        "session_capture_id": session_capture_id,
        "canonical_instrument": symbol,
        "provider": DUKASCOPY,
        "provider_instrument": provider_instrument,
        "source_revision": {
            "archive_manifest_sha256_by_tf": {tf: evidence[tf]["archive_manifest_sha256"]
                                               for tf in exporter.PROFILE},
            "raw_sha256_by_tf": raw_hashes,
        },
        "engine_revision": engine_revision,
        "engine_cutoff": int(cutoff),
        "time_basis": "UTC_VERIFIED",
        "clock_evidence": {"provider": DUKASCOPY, "time_basis": "UTC_VERIFIED",
                           "verified": True,
                           "timestamp_semantics": "UTC",
                           "clock_offset_seconds": 0, "frames": clock_frames},
        "digits": digits,
        "tick_size": 10 ** -digits,
        "candles": candles,
        "quality": {"status": "VALIDATED", "frames": frame_quality,
                    "calendar_gap_classification": "REQUIRES_VERSIONED_PROVIDER_CALENDAR"},
        "auxiliary_inputs": {"spread_available": False,
                             "spread_unavailable_reason": "Dukascopy archive/session CSV has OHLC only"},
    }
    return {"analyses": analyses, "capture": capture}


def capture_evidence(engine, settings, symbols, window, day, cutoff, *, kind, offset_override,
                     repo_root=None, capture_id=None):
    if offset_override not in (None, 0):
        raise ValueError("Las barras de la API Python MT5 están en UTC; no se aplica offset de servidor a OHLC.")
    with engine.connection(settings):
        mt5 = engine.mt5
        resolution = _resolve_symbols(mt5, symbols)
        broker_symbols = {
            symbol: row["broker_symbol"] for symbol, row in resolution["symbols"].items()
            if row.get("status") == "RESOLVED" and row.get("provider") == MT5
        }
        allocation = build_routes(symbols)
        mt5_symbols = provider_symbols(symbols)[MT5]
        report = freshness.build_report(
            mt5, cutoff, mt5_symbols, max_bars=5000,
            interpretation="raw", clock_offset_override=0, clock_source="disabled",
            timeframes=exporter.PROFILE, broker_symbols=broker_symbols,
        )
        offset = report["broker_clock_offset_seconds"]
        report["time_basis"] = "UTC_VERIFIED"
        report["timestamp_semantics"] = "UTC (MetaTrader5 Python rates API)"
        external_results, duka_details, duka_opening, duka_freshness = {}, {}, {}, {}
        archive_root = _archive_root(repo_root) if repo_root is not None else None
        capture_id = str(capture_id or uuid4().hex)
        if len(capture_id) != 32 or any(ch not in "0123456789abcdef" for ch in capture_id):
            raise ValueError("provider capture id must be a UUID hex string")
        capture_root = (Path(repo_root) / "data" / "ict3_provider_captures" / "dukascopy"
                        / window.name / str(day) / capture_id) if repo_root is not None else None
        duka_symbols = provider_symbols(symbols)[DUKASCOPY]
        if duka_symbols and (archive_root is None or capture_root is None):
            raise RuntimeError("Dukascopy archive/capture roots are not configured")
        for symbol in duka_symbols:
            results, proof, merged = _dukascope_snapshot(
                engine, symbol, window, day, cutoff, archive_root, capture_root)
            external_results[symbol] = _dukascopy_capture_payload(
                engine, symbol, allocation[symbol].provider_instrument, capture_id,
                cutoff, results, proof, merged)
            duka_details[symbol] = proof
            resolution["symbols"][symbol]["status"] = "VERIFIED"
            duka_opening[symbol] = {
                "status": "VERIFIED",
                "bars": merged["M15"].require_openings(
                    certification.opening_seconds(window, cutoff)),
            }
            if (results["M15"].get("latest_closed") != cutoff
                    or not all(bar.get("finalized") is True
                               for bar in duka_opening[symbol]["bars"])):
                raise RuntimeError(f"Dukascopy M15 did not verify the session cutoff for {symbol}")
            duka_freshness[symbol] = {
                frame: {"freshness_status": "FRESH" if result.get("latest_closed")
                        == result.get("last_closed_by_tf", {}).get(frame) else "PARTIAL_FEED",
                        "last_bar_open_epoch": (result.get("last_closed_by_tf", {}).get(frame)
                                                 - ({"D1": 86400, "H4": 14400, "H1": 3600,
                                                     "M15": 900}[frame])),
                        "last_bar_close_epoch": result.get("last_closed_by_tf", {}).get(frame)}
                for frame, result in results.items()
            }
            # The actual M15 opening bar is independently read from Dukascopy.
            duka_freshness[symbol]["M15"].update(
                last_bar_open_epoch=cutoff - 900, last_bar_close_epoch=cutoff,
                freshness_status="FRESH")

        for symbol in duka_symbols:
            report.setdefault("results", {})[symbol] = duka_freshness[symbol]
        report["timeframes"] = list(exporter.PROFILE)
        first_clock = freshness.measure_broker_clock(mt5, list(broker_symbols.values()))
        second_clock = _measure_followup_clock(mt5, list(broker_symbols.values()), first_clock)
        followup = second_clock
        if kind == certification.LIVE:
            report["broker_clock"] = first_clock
            captured_at = second_clock.get("system_utc_epoch")
            if type(captured_at) is not int:
                raise RuntimeError("MT5 follow-up UTC system-time sample is incomplete")
        else:
            captured_at = int(utc_now().timestamp())
        report["broker_clock_measurement"] = {"initial": first_clock, "followup": second_clock}
        mt5_rows = {symbol: row for symbol, row in report.get("results", {}).items()}
        duka_source_revision = {
            symbol: {
                frame: {
                    "archive_manifest_sha256": proof.get("archive_manifest_sha256"),
                    "raw_sha256": sorted(str(item.get("sha256"))
                                          for item in proof.get("live_files", [])
                                          if item.get("sha256")),
                }
                for frame, proof in frames.items()
            }
            for symbol, frames in duka_details.items()
        }
        mt5_server = _mt5_server(mt5)
        provider_report = {
            "schema_version": "ict3-provider-freshness/1.0",
            "session": window.name,
            "session_date": str(day),
            "cutoff_utc_epoch": cutoff,
            "providers": {
                MT5: {
                    "provider": MT5,
                    "api": certification.MT5_RATES_API,
                    "source_revision": certification.MT5_RATES_SOURCE_REVISION,
                    # Provider status describes the MT5 rates capture. Tick-clock
                    # availability is retained as diagnostic evidence only.
                    "status": "MEASURED",
                    "clock": first_clock,
                    "clock_followup": second_clock,
                    "bar_time_basis": "UTC_VERIFIED",
                    "timestamp_semantics": "UTC (MetaTrader5 Python rates API)",
                    "clock_offset_applied_to_bars_seconds": 0,
                    "server": mt5_server,
                    "symbols": sorted(broker_symbols),
                },
                DUKASCOPY: {
                    "provider": DUKASCOPY,
                    "api": certification.DUKASCOPY_SESSION_API,
                    "source_revision": duka_source_revision,
                    "status": "VERIFIED" if duka_symbols else "NOT_REQUESTED",
                    "time_basis": "UTC_VERIFIED",
                    "clock_offset_seconds": 0,
                    "timestamp_semantics": "UTC",
                    "symbols": sorted(symbol for symbol, route in allocation.items()
                                      if route.provider == DUKASCOPY),
                    "series": duka_details,
                },
            },
            "symbols": {
                symbol: {
                    "provider": route.provider,
                    "provider_instrument": route.provider_instrument,
                    "clock_offset_seconds": offset if route.provider == MT5 else 0,
                    "status": ("MEASURED" if route.provider == MT5
                               and resolution["symbols"].get(symbol, {}).get("status") == "RESOLVED"
                               else "VERIFIED" if route.provider == DUKASCOPY
                               else "UNAVAILABLE"),
                    "freshness": mt5_rows.get(symbol),
                    "dukascopy": duka_details.get(symbol),
                    "reason": (resolution["symbols"].get(symbol, {}).get("reason")
                               if route.provider == MT5 else None),
                }
                for symbol, route in allocation.items()
            },
        }
        opening = {
            "session": window.name, "session_date": str(day), "cutoff_epoch": cutoff,
            "symbols": {
                symbol: (certification.collect_opening(
                    mt5, broker_symbols.get(symbol), window, cutoff, offset, captured_at)
                    if allocation[symbol].provider == MT5 else {
                        **duka_opening[symbol],
                    })
                for symbol in symbols
            },
        }
    for symbol in duka_symbols:
        for frame in exporter.PROFILE:
            for row in duka_details[symbol][frame]["live_files"]:
                path = row.get("path")
                if path:
                    row["path"] = Path(path).resolve().relative_to(Path(repo_root).resolve()).as_posix()
    return offset, {
        "capture.json": {
            "kind": kind, "captured_at_epoch": captured_at,
            "session": window.name, "session_date": str(day),
            "session_capture_id": capture_id if duka_symbols else None,
            "account_mode": "DEMO", "entry_authorized": False, "broker_clock_followup": followup,
            "source_identity": {
                "provider": "MT5+DUKASCOPY" if duka_symbols else MT5,
                "mt5_server": provider_report["providers"][MT5].get("server"),
                "capture_id": capture_id,
                "providers": {
                    MT5: {
                        "provider": MT5,
                        "api": certification.MT5_RATES_API,
                        "source_revision": certification.MT5_RATES_SOURCE_REVISION,
                        "server": mt5_server,
                        "time_basis": "UTC_VERIFIED",
                        "timestamp_semantics": "UTC (MetaTrader5 Python rates API)",
                        "clock_offset_applied_to_bars_seconds": 0,
                        "symbols": sorted(broker_symbols),
                    },
                    **({DUKASCOPY: {
                        "provider": DUKASCOPY,
                        "api": certification.DUKASCOPY_SESSION_API,
                        "source_revision": duka_source_revision,
                        "time_basis": "UTC_VERIFIED",
                        "timestamp_semantics": "UTC",
                        "clock_offset_seconds": 0,
                        "symbols": sorted(duka_symbols),
                    }} if duka_symbols else {}),
                },
            },
            "timestamp_semantics": ("UTC (MetaTrader5 Python rates API)"
                                    ),
        },
        "freshness_report.json": report,
        "opening_m15.json": opening,
        "symbol_resolution.json": resolution,
        "provider_report.json": provider_report,
        "_external_results": external_results,
    }


def broker_symbol_overrides(evidence):
    """Return only verified, account-scoped canonical-to-broker mappings."""
    resolution = evidence.get("symbol_resolution.json", {}).get("symbols", {})
    return {
        symbol: row["broker_symbol"]
        for symbol, row in resolution.items()
        if row.get("status") == "RESOLVED"
        and row.get("provider") == MT5
        and row.get("canonical_symbol") == symbol
        and isinstance(row.get("broker_symbol"), str)
        and row["broker_symbol"]
    }


def _mt5_server(mt5):
    try:
        account = mt5.account_info()
    except Exception:
        return None
    return getattr(account, "server", None) if account is not None else None


def eligible_capture_symbols(symbols, evidence, routes):
    """Keep only instruments whose own assigned feed has closed, fresh frames."""
    report = evidence.get("freshness_report.json", {})
    resolution = evidence.get("symbol_resolution.json", {}).get("symbols", {})
    results = report.get("results", {})
    selected, exclusions = [], {}
    for symbol in symbols:
        route = routes[symbol]
        row = resolution.get(symbol, {})
        if route.provider == DUKASCOPY:
            status = row.get("status") == "VERIFIED"
            reason = row.get("reason") or "DUKASCOPY_CAPTURE_NOT_VERIFIED"
        else:
            status = row.get("status") == "RESOLVED"
            reason = row.get("reason")
            cells = results.get(symbol, {})
            if status:
                cutoff = report.get("cutoff_epoch")
                bad = {}
                for tf in exporter.PROFILE:
                    cell = cells.get(tf, {})
                    cell_cutoff = cutoff if type(cutoff) is int else cell.get("cutoff_epoch")
                    issue = (freshness.utc_bar_freshness_issue(cell, tf, cell_cutoff)
                             if type(cell_cutoff) is int else "CUTOFF_UTC_MISSING")
                    if issue:
                        bad[tf] = issue
                status = not bad
                if bad:
                    reason = "STALE_OR_INCOMPLETE_FRAMES:" + ",".join(f"{tf}={value}" for tf, value in sorted(bad.items()))
        if status:
            selected.append(symbol)
        else:
            exclusions[symbol] = reason or "SOURCE_NOT_ELIGIBLE"
    return tuple(selected), exclusions


def _measure_followup_clock(mt5, broker_symbols, first_sample, *, timeout_seconds=2.0):
    """Take a distinct second sample even when both reads start in one second."""
    first_epoch = first_sample.get("system_utc_epoch")
    if type(first_epoch) is not int:
        raise RuntimeError("MT5 initial broker-clock sample is incomplete")
    deadline = time.monotonic() + timeout_seconds
    while int(time.time()) <= first_epoch:
        if time.monotonic() >= deadline:
            raise RuntimeError("MT5 broker-clock follow-up sample did not advance")
        time.sleep(0.05)
    return freshness.measure_broker_clock(mt5, broker_symbols)


def run_session(repo, window, *, engine_root=None, requested_day=None, recovery=False, no_publish=False,
                requested_symbols=None, offset_override=None, now_override=None):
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

    engine = exporter.load_engine(str(Path(engine_root).resolve() if engine_root else repo))
    settings = {**engine.config(), "ict3_demo_only": True}
    symbols = tuple(engine.MT5_SYMBOLS) if requested_symbols is None else requested_symbols
    allocation = build_routes(symbols)
    if kind == certification.LIVE and not certification.exact_catalog(symbols):
        raise ValueError("el motor no expone el catálogo exacto de 33 instrumentos")
    if not symbols or set(symbols) - set(engine.MT5_SYMBOLS):
        raise ValueError("la selección contiene instrumentos fuera del catálogo ICT3")
    capture_id = uuid4().hex
    offset, evidence = capture_evidence(
        engine, settings, symbols, window, day, cutoff, kind=kind,
        offset_override=offset_override, repo_root=repo, capture_id=capture_id,
    )
    external_results = evidence.pop("_external_results", {})
    eligible, exclusions = eligible_capture_symbols(symbols, evidence, allocation)
    settings["ict3_broker_symbols"] = broker_symbol_overrides(evidence)
    provider_routes = {
        symbol: {
            "provider": route.provider,
            "provider_instrument": route.provider_instrument,
            "status": ("ROUTED" if route.provider == MT5 else "VERIFIED"),
            "clock_offset_seconds": offset if route.provider == MT5 else 0,
            "reason": exclusions.get(symbol),
        }
        for symbol, route in allocation.items()
    }

    prefix = "local_recovery" if recovery else "local_diagnostic"
    diagnostic = canonical.with_name(f"{prefix}_{window.name}_{uuid4().hex}")
    diagnostic.mkdir(parents=True, exist_ok=False)
    coverage = {
        "schema_version": "ict3-source-coverage/1.0",
        "capture_id": capture_id,
        "session": window.name,
        "cutoff_utc_epoch": cutoff,
        "selected": list(symbols),
        "eligible": list(eligible),
        "excluded": exclusions,
        "mode": "OBSERVE_ONLY_NO_ORDER",
        "entry_authorized": False,
    }
    if not eligible:
        coverage["status"] = "NO_ELIGIBLE_INSTRUMENTS"
        (diagnostic / "coverage.json").write_bytes(exporter.json_bytes(coverage))
        (diagnostic / "capture.json").write_bytes(exporter.json_bytes({
            "capture_id": capture_id, "source": evidence.get("capture.json", {}).get("source_identity"),
            "cutoff_utc_epoch": cutoff, "mode": "OBSERVE_ONLY_NO_ORDER",
            "entry_authorized": False,
        }))
        (diagnostic / "diagnostics.json").write_bytes(exporter.json_bytes(evidence))
        (diagnostic / "local_certification.json").write_bytes(exporter.json_bytes({
            "status": "PARTIAL", "promotable": False, "reason": "NO_ELIGIBLE_INSTRUMENTS",
            "excluded": exclusions,
        }))
        return {"status": "PARTIAL", "promotable": False,
                "snapshot_path": diagnostic.relative_to(repo).as_posix(),
                "eligible": [], "excluded": exclusions, "advance_gpt": False,
                "capture_kind": kind, "ok": kind != certification.LIVE}
    coverage["status"] = "PARTIAL" if exclusions else "ELIGIBLE"
    bundle = exporter.build_bundle(
        engine, cutoff=cutoff, london_date=str(day), out_dir=diagnostic, symbols=eligible,
        broker_offset=offset, window=window, settings=settings,
        provider_routes={key: value for key, value in provider_routes.items() if key in eligible},
        external_results={key: value for key, value in external_results.items() if key in eligible},
        extra_files={**{path: exporter.json_bytes(data) for path, data in evidence.items()},
                     "coverage.json": exporter.json_bytes(coverage)},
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
        "capture_kind": kind, "eligible": list(eligible), "excluded": exclusions,
        "structural_validation": bundle["validation"]["status"],
        "ok": kind != certification.LIVE and bundle["validation"]["ok"],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=os.environ.get("ICT3_ROOT"), required=not os.environ.get("ICT3_ROOT"))
    parser.add_argument("--engine-root", help="checkout del motor y código ICT3; por defecto --repo")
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
            repo, SESSIONS[args.session], engine_root=args.engine_root,
            requested_day=args.date, recovery=args.recovery,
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
