"""Evidence required to promote an ICT 3.0 session snapshot."""
from datetime import date, datetime, timedelta, timezone
from math import isfinite
from pathlib import Path
import re
import sys

import export_london as exporter
import freshness as freshness_tools

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from motor_smc.instrumentos import MT5_SYMBOLS, SESSION_INDEX_ALIASES  # noqa: E402
from provider_routing import DUKASCOPY, MT5, routes as build_routes  # noqa: E402

CATALOG_SIZE = 33
CATALOG_SYMBOLS = tuple(MT5_SYMBOLS)
ROUTES = build_routes(CATALOG_SYMBOLS)
MT5_SYMBOLS = tuple(symbol for symbol, route in ROUTES.items() if route.provider == MT5)
DUKASCOPY_SYMBOLS = tuple(symbol for symbol, route in ROUTES.items() if route.provider == DUKASCOPY)
PROFILE = {"D1", "H4", "H1", "M15"}
MT5_RATES_API = "MetaTrader5.copy_rates_from_pos"
MT5_RATES_SOURCE_REVISION = "MT5_PYTHON_RATES_UTC_OPEN_V1"
DUKASCOPY_SESSION_API = "dukascopy_session.capture_series"
FRAME_SECONDS = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900}
SHA256 = re.compile(r"[0-9a-f]{64}")
PERIOD = 900
LIVE = "LIVE_CURRENT_SESSION"
RECOVERY = "LOCAL_HISTORICAL_RECOVERY"
LOCAL_ONLY = "LOCAL_DIAGNOSTIC"
CERTIFIED = "CANONICAL_CERTIFIED"
EVIDENCE_FILES = {
    "capture.json", "opening_m15.json", "freshness_report.json",
    "symbol_resolution.json", "provider_report.json", "data_quality.json", "validation.json",
}
CHECKS = {
    "cutoff_matches_session_date", "all_requested_symbols_accounted", "no_raw_dump_paths",
    "entry_authorized_preserved_false", "mode_observe_only", "engine_cutoff_preserved",
    "causal_event_times", "no_lifecycle_invented", "causal_poi_times", "compact_size",
    "coverage_hook_present", "freshness_hook_present",
}
INSTRUMENT_FILES = (
    "analysis.json", "analysis.md", "chart_objects.json", "events.json", "liquidity.json", "poi.json",
)


def folder_for(window, session_date):
    return f"{window.report_base}/snapshots/{session_date}/{window.name}"


def exact_catalog(values):
    return (isinstance(values, (list, tuple, set)) and len(values) == CATALOG_SIZE
            and all(isinstance(value, str) for value in values)
            and set(values) == set(CATALOG_SYMBOLS))


def artifact_paths(manifest=None):
    root_files = EVIDENCE_FILES | {"snapshot_global.md"}
    instrument_files = INSTRUMENT_FILES
    if manifest is None:
        instrument_symbols = CATALOG_SYMBOLS
    else:
        instrument_symbols = manifest.get("coverage", {}).get("coverage_by_symbol_tf", {})
        if manifest.get("schema_version") == exporter.SESSION_CAPTURE_SCHEMA_VERSION:
            root_files.add("coverage.json")
            instrument_files += exporter.CAPTURE_INSTRUMENT_FILES
    return root_files | {
        f"instruments/{exporter.safe_symbol(symbol)}/{source}"
        for symbol in instrument_symbols for source in instrument_files
    }


def _valid_prices(bar):
    prices = [bar.get(field) for field in ("open", "high", "low", "close")]
    if not all(type(value) in (int, float) and isfinite(value) for value in prices):
        return False
    opened, high, low, close = prices
    return low <= min(opened, close) <= max(opened, close) <= high


def opening_seconds(window, cutoff):
    periods = 2 if window.name == "london_0830" else 1
    return range(cutoff - periods * PERIOD, cutoff, PERIOD)


def collect_opening(mt5, broker_symbol, window, cutoff, diagnostic_offset, observed_at):
    """Observe finalized UTC M15 only; diagnostic tick offsets never shift rates."""
    if not broker_symbol or observed_at < cutoff:
        return {"status": "MISSING", "bars": [], "reason": "UNRESOLVED_OR_BEFORE_CUTOFF"}
    matches = {opened: [] for opened in opening_seconds(window, cutoff)}
    try:
        rows = mt5.copy_rates_from_pos(broker_symbol, mt5.TIMEFRAME_M15, 1, 512)
        if rows is None:
            raise ValueError("MT5 returned no rates")
        for row in rows:
            opened = int(row["time"])
            if opened in matches:
                matches[opened].append({
                    "open_utc_epoch": opened,
                    "close_utc_epoch": opened + PERIOD,
                    "finalized": True,
                    **{field: float(row[field]) for field in ("open", "high", "low", "close")},
                })
    except (ValueError, TypeError, KeyError, AttributeError, OSError, RuntimeError):
        return {"status": "MISSING", "bars": [], "reason": "MT5_READ_FAILED"}
    if any(len(found) != 1 or not _valid_prices(found[0]) for found in matches.values()):
        return {"status": "MISSING", "bars": [], "reason": "MISSING_DUPLICATE_OR_INVALID_M15"}
    return {"status": "VERIFIED", "bars": [found[0] for found in matches.values()]}


def _opening_valid(proof, window, cutoff):
    expected = list(opening_seconds(window, cutoff))
    bars = proof.get("bars", [])
    return (proof.get("status") == "VERIFIED" and len(bars) == len(expected)
            and all(bar.get("finalized") is True and bar.get("open_utc_epoch") == opened
                    and bar.get("close_utc_epoch") == opened + PERIOD and _valid_prices(bar)
                    for bar, opened in zip(bars, expected)))


def _broker_mapping_valid(symbol, row):
    if (row.get("status") != "RESOLVED"
            or row.get("canonical_symbol") != symbol
            or row.get("provider") != MT5
            or row.get("provider_instrument") != symbol):
        return False
    allowed = {symbol}
    alias = SESSION_INDEX_ALIASES.get(symbol)
    if alias:
        allowed.add(alias[0])
    return row.get("broker_symbol") in allowed


def _frames_ok(rows):
    return isinstance(rows, (list, tuple, dict)) and len(rows) == len(PROFILE) and set(rows) == PROFILE


def instrument_artifact_valid(path, document, engine_cutoff):
    """Check engine evidence independently of its structural report."""
    _, symbol, name = path.split("/")
    if name == "events.json":
        return (
            document.get("instrument") == symbol and document.get("mode") == exporter.EXPECTED_MODE
            and isinstance(document.get("events"), list)
            and all(event.get("entry_authorized") is False and event.get("mode") == exporter.EXPECTED_MODE
                    for event in document["events"])
        )
    context = document.get("ict3", {})
    frames = document.get("exported_frames", {})
    return (
        document.get("symbol") == symbol and document.get("frame") == "M15"
        and document.get("enabled") is True and context.get("mode") == exporter.EXPECTED_MODE
        and isinstance(context.get("events"), list)
        and all(event.get("entry_authorized") is False and event.get("mode") == exporter.EXPECTED_MODE
                for event in context["events"])
        and type(document.get("asof")) is int and document["asof"] <= engine_cutoff
        and document.get("latest_closed") == engine_cutoff and _frames_ok(frames)
        and all(row.get("enabled") is True and type(row.get("latest_closed")) is int
                and 0 < row["latest_closed"] <= engine_cutoff for row in frames.values())
        and frames["M15"]["latest_closed"] == engine_cutoff
    )


def _engine_symbol_ok(coverage, freshness, quality, engine_cutoff):
    close_by_tf = quality.get("last_closed_by_tf", {})
    return (
        _frames_ok(coverage) and _frames_ok(freshness) and _frames_ok(close_by_tf)
        and type(quality.get("asof")) is int and quality["asof"] <= engine_cutoff
        and quality.get("status") == "FRESH" and quality.get("latest_closed") == engine_cutoff
        and close_by_tf["M15"] == engine_cutoff
        and all(type(close) is int and 0 < close <= engine_cutoff
                and coverage[tf].get("present") is True
                and coverage[tf].get("last_closed") == close
                and freshness[tf].get("last_closed") == close
                for tf, close in close_by_tf.items())
        and freshness["M15"].get("freshness_status") == "FRESH"
    )


def _clock_sample_ok(clock, capture_at, offset):
    measured = clock.get("system_utc_epoch")
    raw = clock.get("offset_seconds_raw")
    return (
        type(offset) is int and -43200 <= offset <= 50400
        and clock.get("source") == "max_last_tick_time"
        and clock.get("override_applied") is False
        and clock.get("offset_seconds") == offset
        and type(raw) is int and abs(raw - offset) <= 120
        and type(measured) is int and abs(measured - capture_at) <= 120
        and clock.get("broker_clock_epoch") == measured + raw
        and type(clock.get("symbols_used")) is int and clock["symbols_used"] > 0
    )


def _dukascopy_proof_ok(provider_report, capture_at, window, day):
    series = provider_report.get("providers", {}).get(DUKASCOPY, {}).get("series", {})
    start = window.capture_at(day).timestamp()
    end = window.read_at(day).timestamp()
    for symbol in DUKASCOPY_SYMBOLS:
        frames = series.get(symbol, {})
        if set(frames) != PROFILE:
            return False
        for frame in PROFILE:
            proof = frames[frame]
            if not SHA256.fullmatch(str(proof.get("archive_manifest_sha256", ""))):
                return False
            revisions = proof.get("archive_live_revisions", [])
            if not isinstance(revisions, list) or any(
                    type(item.get("open_epoch")) is not int
                    or item["open_epoch"] > int(window.cutoff(day).timestamp())
                    or not SHA256.fullmatch(str(item.get("archive_bar_sha256", "")))
                    or not SHA256.fullmatch(str(item.get("live_bar_sha256", "")))
                    for item in revisions):
                return False
            archives = proof.get("archive_chunks", [])
            if len(archives) < 24 or any(
                    not SHA256.fullmatch(str(item.get("sha256", "")))
                    or type(item.get("bytes")) is not int or item["bytes"] <= 0
                    or type(item.get("rows")) is not int or item["rows"] <= 0
                    or Path(str(item.get("path", ""))).is_absolute()
                    or ".." in Path(str(item.get("path", ""))).parts
                    for item in archives):
                return False
            live_files = proof.get("live_files", [])
            if not live_files:
                return False
            empty_current_d1 = False
            for item in live_files:
                if (not SHA256.fullmatch(str(item.get("sha256", "")))
                        or type(item.get("bytes")) is not int or item["bytes"] < 0
                        or type(item.get("opened_bars")) is not int
                        or item["opened_bars"] < 0):
                    return False
                utc_date = item.get("utc_date")
                if utc_date not in {day.isoformat(), (day - timedelta(days=1)).isoformat()}:
                    return False
                if item["opened_bars"] == 0:
                    if frame != "D1" or utc_date != day.isoformat():
                        return False
                    if item.get("latest_open_epoch") is not None:
                        return False
                    empty_current_d1 = True
                else:
                    latest_open = item.get("latest_open_epoch")
                    if (item["bytes"] <= 0 or type(latest_open) is not int
                            or latest_open > int(window.cutoff(day).timestamp())
                            or latest_open % FRAME_SECONDS[frame]
                            or datetime.fromtimestamp(latest_open, timezone.utc).date().isoformat()
                            != utc_date):
                        return False
                path = Path(str(item.get("path", "")))
                if path.is_absolute() or ".." in path.parts or path.suffix.casefold() != ".csv":
                    return False
                observed = item.get("fetched_at_utc")
                try:
                    observed_at = datetime.fromisoformat(str(observed).replace("Z", "+00:00"))
                except ValueError:
                    return False
                if (observed_at.tzinfo is None or not start <= observed_at.timestamp() < end
                        or observed_at.timestamp() > capture_at):
                    return False
            live_dates = {item["utc_date"] for item in live_files}
            if any(item["open_epoch"] % FRAME_SECONDS[frame]
                   or datetime.fromtimestamp(item["open_epoch"], timezone.utc).date().isoformat()
                   not in live_dates for item in revisions):
                return False
            marker = proof.get("engine_tail_marker")
            current_file = next((item for item in live_files
                                 if item["utc_date"] == day.isoformat()), None)
            current_open = int(window.cutoff(day).timestamp()) // FRAME_SECONDS[frame] \
                * FRAME_SECONDS[frame]
            if empty_current_d1:
                if marker is None:
                    return False
            if marker is not None:
                if (not isinstance(marker, dict)
                        or marker != {"open_epoch": current_open,
                               "prior_closed_open_epoch": marker.get("prior_closed_open_epoch"),
                               "source": "Dukascopy timeframe boundary",
                               "ohlc_consumed": False}
                        or type(marker.get("prior_closed_open_epoch")) is not int
                        or marker["prior_closed_open_epoch"] + FRAME_SECONDS[frame] != current_open
                        or current_file is None
                        or current_file.get("latest_open_epoch") == current_open):
                    return False
            elif current_file is None or current_file.get("latest_open_epoch") != current_open:
                return False
    return True


def _live_clock_ok(report, followup, capture_at, offset):
    primary = report.get("broker_clock", {})
    return (_clock_sample_ok(primary, capture_at, offset)
            and _clock_sample_ok(followup, capture_at, offset)
            and followup["system_utc_epoch"] > primary["system_utc_epoch"]
            and followup["broker_clock_epoch"] >= primary["broker_clock_epoch"])


def _tick_sample_ok(clock, capture_at):
    """Corroborate server tick progression without applying it to UTC OHLC."""
    system_epoch = clock.get("system_utc_epoch")
    raw = clock.get("offset_seconds_raw")
    snap = clock.get("snap_seconds")
    if type(snap) is not int or snap <= 0 or type(raw) is not int:
        return False
    snapped = int(round(raw / snap) * snap)
    return (
        clock.get("source") == "max_last_tick_time"
        and clock.get("override_applied") is False
        and clock.get("offset_seconds") == snapped
        and -43200 <= raw <= 50400
        and type(system_epoch) is int and abs(system_epoch - capture_at) <= 120
        and clock.get("broker_clock_epoch") == system_epoch + raw
        and type(clock.get("symbols_used")) is int and clock["symbols_used"] > 0
    )


def _tick_corroboration_ok(initial, followup, capture_at):
    return (
        _tick_sample_ok(initial, capture_at) and _tick_sample_ok(followup, capture_at)
        and followup["system_utc_epoch"] > initial["system_utc_epoch"]
        and followup["broker_clock_epoch"] >= initial["broker_clock_epoch"]
    )


def _system_utc_capture_ok(initial, followup, capture_at):
    """Validate capture timing from local UTC samples, independent of broker ticks."""
    first_epoch = initial.get("system_utc_epoch")
    followup_epoch = followup.get("system_utc_epoch")
    return (
        type(capture_at) is int and type(first_epoch) is int and type(followup_epoch) is int
        and 0 < first_epoch < followup_epoch
        and abs(first_epoch - capture_at) <= 120
        and abs(followup_epoch - capture_at) <= 120
    )


def _utc_capture_ok(capture, report, provider_report, cutoff, engine_cutoff):
    if not all(isinstance(value, dict) for value in (capture, report, provider_report)):
        return False
    providers = provider_report.get("providers")
    if not isinstance(providers, dict):
        return False
    mt5 = providers.get(MT5, {})
    duka = providers.get(DUKASCOPY, {})
    if not isinstance(mt5, dict) or not isinstance(duka, dict):
        return False
    semantics = "UTC (MetaTrader5 Python rates API)"
    source_identity = capture.get("source_identity")
    if not isinstance(source_identity, dict):
        return False
    source_identities = source_identity.get("providers")
    if not isinstance(source_identities, dict):
        return False
    mt5_identity = source_identities.get(MT5, {})
    duka_identity = source_identities.get(DUKASCOPY, {})
    if not isinstance(mt5_identity, dict) or not isinstance(duka_identity, dict):
        return False
    mt5_symbols = mt5.get("symbols")
    duka_symbols = duka.get("symbols")
    duka_series = duka.get("series", {})
    if not isinstance(duka_series, dict) or any(not isinstance(frames, dict)
                                                for frames in duka_series.values()):
        return False
    duka_revision = {
        symbol: {
            frame: {
                "archive_manifest_sha256": proof.get("archive_manifest_sha256"),
                "raw_sha256": sorted(str(item.get("sha256"))
                                      for item in proof.get("live_files", [])
                                      if item.get("sha256")),
            }
            for frame, proof in frames.items()
        }
        for symbol, frames in duka_series.items()
    }
    duka_revision_valid = bool(duka_revision) and all(
        set(frames) == PROFILE
        and all(SHA256.fullmatch(str(source.get("archive_manifest_sha256", "")))
                and isinstance(source.get("raw_sha256"), list)
                and source["raw_sha256"]
                and all(SHA256.fullmatch(str(digest)) for digest in source["raw_sha256"])
                for source in frames.values())
        for frames in duka_revision.values()
    )
    mt5_contract = {
        "provider": MT5,
        "api": MT5_RATES_API,
        "source_revision": MT5_RATES_SOURCE_REVISION,
        "server": mt5.get("server"),
        "time_basis": "UTC_VERIFIED",
        "timestamp_semantics": semantics,
        "clock_offset_applied_to_bars_seconds": 0,
        "symbols": mt5_symbols,
    }
    duka_contract = {
        "provider": DUKASCOPY,
        "api": DUKASCOPY_SESSION_API,
        "source_revision": duka_revision,
        "time_basis": "UTC_VERIFIED",
        "timestamp_semantics": "UTC",
        "clock_offset_seconds": 0,
        "symbols": duka_symbols,
    }
    return (
        capture.get("timestamp_semantics") == semantics
        and report.get("time_basis") == "UTC_VERIFIED"
        and report.get("timestamp_semantics") == semantics
        and report.get("clock_interpretation") == "raw"
        and report.get("broker_clock_offset_seconds") == 0
        and report.get("cutoff_epoch") == int(cutoff)
        and report.get("engine_cutoff_epoch") == int(engine_cutoff) == int(cutoff)
        and mt5.get("bar_time_basis") == "UTC_VERIFIED"
        and mt5.get("timestamp_semantics") == semantics
        and mt5.get("clock_offset_applied_to_bars_seconds") == 0
        and mt5.get("provider") == MT5
        and mt5.get("api") == MT5_RATES_API
        and mt5.get("source_revision") == MT5_RATES_SOURCE_REVISION
        and isinstance(mt5_symbols, list) and mt5_symbols
        and all(isinstance(symbol, str) and symbol for symbol in mt5_symbols)
        and len(mt5_symbols) == len(set(mt5_symbols))
        and isinstance(mt5.get("server"), str) and mt5["server"].strip()
        and mt5_identity == mt5_contract
        and duka.get("provider") == DUKASCOPY
        and duka.get("api") == DUKASCOPY_SESSION_API
        and duka.get("time_basis") == "UTC_VERIFIED"
        and duka.get("timestamp_semantics") == "UTC"
        and duka.get("clock_offset_seconds") == 0
        and duka.get("source_revision") == duka_revision
        and duka_revision_valid
        and isinstance(duka_symbols, list) and duka_symbols
        and duka_symbols == sorted(duka_series)
        and duka_identity == duka_contract
    )


def assess(window, session_date, manifest, evidence):
    """Recompute local eligibility from both local and downloaded bundle bytes."""
    day = date.fromisoformat(str(session_date))
    cutoff = int(window.cutoff(day).timestamp())
    capture = evidence["capture.json"]
    capture_at = capture.get("captured_at_epoch")
    kind = capture.get("kind")
    validation = evidence["validation.json"]
    opening = evidence["opening_m15.json"]
    quality = evidence["data_quality.json"]
    fresh_report = evidence["freshness_report.json"]
    resolution = evidence["symbol_resolution.json"]
    provider_report = evidence["provider_report.json"]
    offset = manifest.get("broker_clock_offset_seconds")
    engine_cutoff = cutoff + offset if type(offset) is int else None
    expected_id_prefix = f"{window.name.replace('_', '')}_{day:%Y%m%d}_{cutoff}_"
    doc_id = manifest.get("snapshot_id")
    coverage = manifest.get("coverage", {}).get("coverage_by_symbol_tf", {})
    freshness = manifest.get("freshness", {}).get("freshness_by_symbol_tf", {})
    quality_rows = quality.get("per_symbol", {})
    opening_rows = opening.get("symbols", {})
    report_rows = fresh_report.get("results", {})
    resolved = resolution.get("symbols", {})
    broker_names = [resolved.get(symbol, {}).get("broker_symbol") for symbol in MT5_SYMBOLS]
    allocation = build_routes(CATALOG_SYMBOLS)
    checks = validation.get("checks", [])
    found_checks = {row.get("name"): row.get("passed") is True for row in checks}

    gates = {
        "structural_validation": (
            validation.get("scope") == "BUNDLE_STRUCTURE" and validation.get("ok") is True
            and validation.get("status") == "PASS" and manifest.get("validation_ok") is True
            and manifest.get("validation_status") == "PASS" and len(found_checks) == len(checks)
            and CHECKS <= found_checks.keys() and all(found_checks.values())
        ),
        "session_identity": (
            window.is_weekday(day) and manifest.get("session") == window.name
            and validation.get("session") == window.name
            and manifest.get("session_date") == validation.get("session_date") == str(day)
            and manifest.get("snapshot_cutoff_utc") == validation.get("cutoff") == cutoff
            and manifest.get("snapshot_cutoff_local") == window.cutoff(day).isoformat()
            and manifest.get("expected_cutoff_from_date") == cutoff and manifest.get("cutoff_matches_date") is True
            and isinstance(doc_id, str) and doc_id.startswith(expected_id_prefix)
            and validation.get("snapshot_id") == quality.get("snapshot_id") == doc_id
            and opening.get("session") == window.name and opening.get("session_date") == str(day)
            and opening.get("cutoff_epoch") == cutoff
            and capture.get("session") == window.name and capture.get("session_date") == str(day)
        ),
        "live_capture": (
            kind == LIVE and type(capture_at) is int
            and window.capture_at(day).timestamp() <= capture_at < window.read_at(day).timestamp()
            and _dukascopy_proof_ok(provider_report, capture_at, window, day)
        ),
        "capture_clock_utc": (
            type(capture_at) is int
            and offset == 0 and engine_cutoff == cutoff
            and quality.get("broker_clock_offset_seconds") == 0
            and quality.get("engine_cutoff") == engine_cutoff
            and _utc_capture_ok(capture, fresh_report, provider_report, cutoff, engine_cutoff)
            and _system_utc_capture_ok(
                provider_report.get("providers", {}).get(MT5, {}).get("clock", {}),
                provider_report.get("providers", {}).get(MT5, {}).get("clock_followup", {}),
                capture_at)
        ),
        "requested_catalog": exact_catalog(manifest.get("symbols_requested")),
        "provider_routing": (
            exact_catalog(list(resolved)) and exact_catalog(list(provider_report.get("symbols", {})))
            and all(resolved[symbol].get("provider") == route.provider
                    and resolved[symbol].get("provider_instrument") == route.provider_instrument
                    and provider_report["symbols"][symbol].get("provider") == route.provider
                    and provider_report["symbols"][symbol].get("provider_instrument") == route.provider_instrument
                    for symbol, route in allocation.items())
            and all(resolved[symbol].get("status") == "RESOLVED"
                    and isinstance(resolved[symbol].get("broker_symbol"), str)
                    and resolved[symbol].get("broker_symbol")
                    for symbol in MT5_SYMBOLS)
            and all(resolved[symbol].get("provider") == DUKASCOPY
                    and resolved[symbol].get("broker_symbol") is None
                    for symbol in DUKASCOPY_SYMBOLS)
            and len({name.casefold() for name in broker_names
                     if isinstance(name, str) and name}) == len(MT5_SYMBOLS)
        ),
        "provider_specific_provenance": (
            provider_report.get("providers", {}).get(MT5, {}).get("status") == "MEASURED"
            and provider_report.get("providers", {}).get(MT5, {}).get("bar_time_basis") == "UTC_VERIFIED"
            and provider_report.get("providers", {}).get(MT5, {}).get("timestamp_semantics")
                == "UTC (MetaTrader5 Python rates API)"
            and provider_report.get("providers", {}).get(MT5, {}).get("clock_offset_applied_to_bars_seconds") == 0
            and provider_report.get("providers", {}).get(DUKASCOPY, {}).get("clock_offset_seconds") == 0
            and provider_report.get("providers", {}).get(DUKASCOPY, {}).get("timestamp_semantics") == "UTC"
            and all(provider_report.get("symbols", {}).get(symbol, {}).get("status")
                    in {"MEASURED", "UNAVAILABLE", "VERIFIED"}
                    for symbol in CATALOG_SYMBOLS)
        ),
        "all_requested_symbols_accounted": (
            exact_catalog(manifest.get("symbols_requested"))
            and set(manifest.get("symbols_exported", []))
                | {row.get("symbol") for row in manifest.get("symbols_stale", [])}
                | {row.get("symbol") for row in manifest.get("symbols_unavailable", [])}
                == set(CATALOG_SYMBOLS)
            and not (set(manifest.get("symbols_exported", []))
                     & ({row.get("symbol") for row in manifest.get("symbols_stale", [])}
                        | {row.get("symbol") for row in manifest.get("symbols_unavailable", [])}))
        ),
        "timeframe_profile": (
            _frames_ok(manifest.get("profile")) and _frames_ok(quality.get("profile"))
            and _frames_ok(fresh_report.get("timeframes"))
        ),
        "observe_only": (
            manifest.get("engine_mode") == exporter.EXPECTED_MODE
            and capture.get("account_mode") == "DEMO" and capture.get("entry_authorized") is False
        ),
        "complete_artifact_inventory": (
            manifest.get("file_count") == len(artifact_paths(manifest))
            and {entry["path"] for entry in manifest.get("files", [])} == artifact_paths(manifest)
            and exporter.manifest_payload_budget_ok(manifest)
        ),
    }

    verified, issues = [], {}
    for symbol in MT5_SYMBOLS:
        problems = []
        row = resolved.get(symbol, {})
        if not _broker_mapping_valid(symbol, row):
            problems.append("BROKER_SYMBOL_UNRESOLVED")
        if not _opening_valid(opening_rows.get(symbol, {}), window, cutoff):
            problems.append("OPENING_M15_NOT_VERIFIED")
        candle = report_rows.get(symbol, {}).get("M15", {})
        # Generic historical gaps are diagnostic. Exact finalized opening OHLC
        # and corroborating feed timestamps determine freshness at the cutoff.
        if (not _frames_ok(report_rows.get(symbol, {}))
                or any(freshness_tools.utc_bar_freshness_issue(
                    report_rows.get(symbol, {}).get(tf, {}), tf, cutoff) is not None
                       for tf in PROFILE)
                or candle.get("last_bar_open_epoch") != cutoff - PERIOD
                or candle.get("last_bar_close_epoch") != cutoff):
            problems.append("MT5_M15_NOT_AT_CUTOFF")
        symbol_cutoff = quality_rows.get(symbol, {}).get("engine_cutoff", engine_cutoff)
        if type(symbol_cutoff) is not int or not _engine_symbol_ok(
                coverage.get(symbol, {}), freshness.get(symbol, {}),
                quality_rows.get(symbol, {}), symbol_cutoff):
            problems.append("ENGINE_PROFILE_OR_M15_NOT_AT_CUTOFF")
        if problems:
            issues[symbol] = problems
        else:
            verified.append(symbol)

    verified_set = set(verified)
    duka_verified = set()
    for symbol in DUKASCOPY_SYMBOLS:
        source = provider_report.get("symbols", {}).get(symbol, {})
        candle = report_rows.get(symbol, {}).get("M15", {})
        source_cutoff = quality_rows.get(symbol, {}).get("engine_cutoff")
        if (source.get("status") == "VERIFIED" and symbol in coverage and symbol in quality_rows
                and type(source_cutoff) is int
                and _opening_valid(opening_rows.get(symbol, {}), window, cutoff)
                and _frames_ok(report_rows.get(symbol, {}))
                and candle.get("freshness_status") in {"FRESH", "PARTIAL_FEED"}
                and candle.get("last_bar_open_epoch") == cutoff - PERIOD
                and candle.get("last_bar_close_epoch") == cutoff
                and _engine_symbol_ok(coverage.get(symbol, {}), freshness.get(symbol, {}),
                                      quality_rows.get(symbol, {}), source_cutoff)):
            duka_verified.add(symbol)
    all_verified = verified_set | duka_verified
    coverage_status = "FULL" if all_verified == set(CATALOG_SYMBOLS) else "PARTIAL"
    technical_pass = all(gates.values()) and not issues
    eligible = technical_pass and coverage_status == "FULL"
    promotable = technical_pass and kind == LIVE
    return {
        "status": ("LOCAL_CANONICAL_CANDIDATE" if eligible else
                   "LOCAL_PARTIAL_CANDIDATE" if promotable else "CANONICAL_BLOCKED"),
        "eligible": eligible,
        "promotable": promotable,
        "technical_status": "PASS" if technical_pass else "FAIL",
        "coverage_status": coverage_status,
        "checks": gates,
        "symbols_expected": CATALOG_SIZE,
        "symbols_verified": len(all_verified),
        "verified_symbols": sorted(all_verified),
        "coverage_missing": sorted(set(CATALOG_SYMBOLS) - all_verified),
        "issues_by_symbol": issues,
    }
