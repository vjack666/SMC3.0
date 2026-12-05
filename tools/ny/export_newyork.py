#!/usr/bin/env python3
"""ICT 3.0 · snapshot independiente de la apertura de Nueva York (08:00 ET).

Reutiliza los constructores del exportador de Londres sin modificarlos.
Solo escritura local en reports/ict3_newyork/. Sin publicacion, sin tareas,
sin alertas y sin ordenes.

Uso:
  .venv/Scripts/python.exe tools/ny/export_newyork.py --repo . --date YYYY-MM-DD
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import sys
import time
from datetime import date as date_cls, datetime, time as time_cls, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
LONDON_TOOLS = REPO / "tools" / "london"
for entry in (str(HERE), str(LONDON_TOOLS)):
    if entry not in sys.path:
        sys.path.insert(0, entry)
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import export_london as ex          # noqa: E402  (constructores reales del motor)
import freshness as fr              # noqa: E402  (reloj del broker)
import ict3_rules                    # noqa: E402

NY = ZoneInfo("America/New_York")
EC = ZoneInfo("America/Guayaquil")
UTC = timezone.utc
OPEN_LOCAL = time_cls(8, 0)          # configuracion del dashboard: sesiones.py:28
CUTOFF_MINUTE = 15
SCHEMA = "ict3-newyork-snapshot/1.1"
SOURCE_REPOSITORY = "https://github.com/vjack666/SMC3.0"
PROVIDER = "MetaTrader5"
DEFAULT_ROOT = "reports/ict3_newyork"


# --------------------------------------------------------------------------
# Tiempo: IANA, sin offsets fijos
# --------------------------------------------------------------------------
def resolve_session(date_str: str, minute: int = CUTOFF_MINUTE) -> dict:
    day = date_cls.fromisoformat(date_str)
    opened = datetime.combine(day, OPEN_LOCAL, NY)
    cutoff = datetime.combine(day, time_cls(8, minute), NY)
    return {
        "session_date": day.isoformat(),
        "open_new_york": opened.isoformat(),
        "open_guayaquil": opened.astimezone(EC).isoformat(),
        "open_utc": opened.astimezone(UTC).isoformat(),
        "open_utc_epoch": int(opened.timestamp()),
        "cutoff_new_york": cutoff.isoformat(),
        "cutoff_guayaquil": cutoff.astimezone(EC).isoformat(),
        "cutoff_utc": cutoff.astimezone(UTC).isoformat(),
        "cutoff_utc_epoch": int(cutoff.timestamp()),
        "ny_tzname": cutoff.tzname(),
        "is_london_dst": bool(datetime.combine(day, time_cls(12), ZoneInfo("Europe/London")).dst()),
        "is_ny_dst": bool(datetime.combine(day, time_cls(12), NY).dst()),
    }


def mt5_clock(epoch: int | None, offset: int) -> str | None:
    """Epoch real UTC representado en el reloj codificado de MT5."""
    if epoch is None:
        return None
    return datetime.fromtimestamp(int(epoch) + int(offset), UTC).isoformat().replace("+00:00", "Z")


# --------------------------------------------------------------------------
# Salida compacta ( hashes sobre bytes LF, como GitHub )
# --------------------------------------------------------------------------
def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(ex.json_bytes(data))


def build_manifest_files(files: dict, extra: dict) -> dict:
    hashed = {p: v for p, v in files.items() if p != "manifest.json"}
    return {
        "hash_basis": ex.HASH_BASIS,
        "file_count": len(hashed),
        "total_bytes": sum(len(ex.lf_normalize(v)) for v in hashed.values()),
        "files": [{"path": p, "bytes": len(ex.lf_normalize(hashed[p])),
                   "sha256": ex.sha256_lf(hashed[p])} for p in sorted(hashed)],
    }


def collect_opening_m15(mt5, symbol: str, cutoff: int, offset: int, observed_at: int) -> dict:
    """Prove the completed 08:00–08:15 ET M15 from MT5 position >= 1."""
    if observed_at < cutoff:
        return {"status": "MISSING", "reason": "BEFORE_CUTOFF", "bars": []}
    try:
        rows = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 1, 512)
        if rows is None:
            raise ValueError("missing rates")
        opened = cutoff - 900
        matches = []
        for row in rows:
            real_open = int(row["time"]) - offset
            if real_open != opened:
                continue
            bar = {"open_utc_epoch": real_open, "close_utc_epoch": real_open + 900,
                   "open_utc": ex.iso_utc(real_open), "close_utc": ex.iso_utc(real_open + 900),
                   "finalized": True}
            bar.update({key: float(row[key]) for key in ("open", "high", "low", "close")})
            matches.append(bar)
        if len(matches) != 1:
            return {"status": "MISSING", "reason": "MISSING_OR_DUPLICATE_OPENING_M15", "bars": []}
        bar = matches[0]
        if not (bar["low"] <= min(bar["open"], bar["close"])
                <= max(bar["open"], bar["close"]) <= bar["high"]):
            return {"status": "MISSING", "reason": "INVALID_OPENING_M15_OHLC", "bars": []}
        return {"status": "VERIFIED", "bars": [bar]}
    except (ValueError, TypeError, KeyError, AttributeError, OSError, RuntimeError):
        return {"status": "MISSING", "reason": "MT5_READ_FAILED", "bars": []}


def opening_proof_valid(proof: dict, cutoff: int) -> bool:
    if not isinstance(proof, dict) or proof.get("status") != "VERIFIED":
        return False
    bars = proof.get("bars")
    if not isinstance(bars, list) or len(bars) != 1:
        return False
    bar = bars[0]
    opened = cutoff - 900
    try:
        return (bar.get("finalized") is True and bar.get("open_utc_epoch") == opened
                and bar.get("close_utc_epoch") == cutoff
                and bar.get("open_utc") == ex.iso_utc(opened)
                and bar.get("close_utc") == ex.iso_utc(cutoff)
                and bar.get("low") <= min(bar.get("open"), bar.get("close"))
                <= max(bar.get("open"), bar.get("close")) <= bar.get("high"))
    except (TypeError, ValueError, AttributeError):
        return False


# --------------------------------------------------------------------------
# Texto legible por IA, generado desde campos reales
# --------------------------------------------------------------------------
def md_instrument(symbol: str, primary: dict, proof: dict, poi: dict, events: dict,
                  analysis: dict, session: dict, offset: int) -> str:
    bars = proof.get("bars", [])
    first = bars[0] if bars else {}
    second = bars[1] if len(bars) > 1 else {}
    box = (first.get("high"), first.get("low"))
    rel = "sin datos de caja"
    if box[0] is not None and box[1] is not None and second.get("close") is not None:
        close = second["close"]
        if close > box[0]:
            rel = f"cierre {close} por encima del máximo {box[0]} de la caja (+{round(close-box[0], 5)})"
        elif close < box[1]:
            rel = f"cierre {close} por debajo del mínimo {box[1]} de la caja ({round(close-box[1], 5)})"
        else:
            rel = f"cierre {close} dentro de la caja [{box[1]}, {box[0]}]"
    if len(bars) == 1 and box[0] is not None and box[1] is not None:
        rel = f"rango inicial 08:00-08:15: low={box[1]}, high={box[0]}"
    ict3 = primary.get("ict3", {}) or {}
    regime = primary.get("regime", {}) or {}
    lines = [
        f"# {symbol} — ICT 3.0 · apertura Nueva York {session['session_date']}\n",
        f"> Salida real de `ict.ict_chart`, revisión `{primary.get('source')}`. "
        f"Modo: **{ict3.get('mode')}**. Sin autorización de operación.\n",
        "## Sesión y corte\n",
        f"- Apertura configurada: 08:00 America/New_York = {session['open_utc']} UTC = "
        f"{session['open_guayaquil']} Ecuador = {mt5_clock(session['open_utc_epoch'], offset)} reloj MT5.",
        f"- Corte: 08:15 America/New_York = {session['cutoff_utc']} UTC = "
        f"{session['cutoff_guayaquil']} Ecuador = {mt5_clock(session['cutoff_utc_epoch'], offset)} reloj MT5.",
        f"- Offset del broker: `{offset}` s. Los epochs nativos del motor están en reloj MT5.",
        "",
        "## Primera M15 cerrada verificada\n",
    ]
    for i, bar in enumerate(bars, 1):
        lines.append(
            f"- M15 #{i}: abre {bar.get('open_utc')} (real UTC), cierra {bar.get('close_utc')}; "
            f"O {bar.get('open')} H {bar.get('high')} L {bar.get('low')} C {bar.get('close')}; "
            f"finalizada={bar.get('finalized')}.")
    lines += [
        f"- Rango inicial de Nueva York: {rel}.",
        f"- Estado de la prueba: `{proof.get('status')}`; motor: `{proof.get('engine_status')}`.",
        "",
        "## Estructura y eventos del motor\n",
        f"- Régimen D1/H4/H1/M15: " + ", ".join(f"{k}={regime.get(k, '-')}" for k in ("D1", "H4", "H1", "M15")),
        f"- Sesgo `{primary.get('bias')}`, estado `{primary.get('status')}`, motivo `{primary.get('context_reason')}`.",
        f"- Eventos ICT3: {len(events.get('events', []))}; POI/zonas: poi={len(poi.get('pois', []))}, "
        f"marks={len(primary.get('marks', []))}.",
        f"- `asof` real UTC: `{analysis.get('asof_real_utc')}`; última M15 cerrada real UTC: "
        f"`{analysis.get('latest_closed_real_utc')}`.",
        "- No se inventa lifecycle por zona; no se usan velas posteriores al corte.",
        "",
        f"## Grafo de trading {ict3_rules.VERSION}\n",
        "Regla ejecutada en modo `OBSERVE_ONLY_NO_ORDER`; reporta el primer requisito pendiente y nunca autoriza órdenes.",
    ]
    for event in (ict3.get("events", []) or []):
        trace = event.get("decision_trace") or {}
        if trace:
            lines.append(
                f"- Evento `{event.get('event_id', '-')}`: {trace.get('outcome', 'WAIT')}; "
                f"siguiente comprobación `{trace.get('next_check') or 'ninguna'}`; "
                f"motivo `{trace.get('reason') or '-'}`; etapas completas={len(trace.get('passed', []))}.")
    lines.append("")
    lines += [
        "## Procedencia del snapshot\n",
        "- `decision_trace` procede del motor ICT3 y conserva la identidad de cada evento al corte.",
        "- GRAFO_TRADING.md conserva casos consultables; la regla ejecutable no altera las velas ni usa esos casos como evidencia.",
        "",
    ]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# Construcción del bundle
# --------------------------------------------------------------------------
def collect_opening_context(mt5, symbols, session, observed_at):
    cutoff = session["cutoff_utc_epoch"]
    clock = fr.measure_broker_clock(mt5, symbols, 3600)
    offset = int(clock["offset_seconds"])
    if clock.get("source") != "max_last_tick_time" or not clock.get("symbols_used"):
        raise RuntimeError("No se pudo medir el reloj del broker con ticks actuales")
    proofs = {}
    missing = []
    for symbol in symbols:
        proof = collect_opening_m15(mt5, symbol, cutoff, offset, observed_at)
        if opening_proof_valid(proof, cutoff):
            proofs[symbol] = proof
        else:
            missing.append({"symbol": symbol, "reason": proof.get("reason", "OPENING_PAIR_NOT_VERIFIED")})
    return {"clock": clock, "offset": offset, "proofs": proofs, "missing": missing}


def build_bundle_newyork(engine, symbols, session, observed_at, opening_context, *, capture_settings=None):
    cutoff = session["cutoff_utc_epoch"]
    clock = opening_context["clock"]
    offset = int(opening_context["offset"])
    proofs = dict(opening_context["proofs"])
    missing = list(opening_context["missing"])
    engine_cutoff = cutoff + offset

    settings = engine.config() if capture_settings is None else capture_settings
    files, records, coverage_tf, freshness_tf = {}, [], {}, {}
    provenance_records = []
    exported, stale, unavailable = [], [], []
    for symbol in symbols:
        if symbol not in proofs:
            continue
        try:
            results = {tf: ex.jsonable(engine.ict_chart(settings, symbol, tf, engine_cutoff))
                       for tf in ex.PROFILE}
            primary = results[ex.DEFAULT_FRAME]
            if not primary.get("enabled", True):
                unavailable.append({"symbol": symbol, "reason": primary.get("reason") or "ENGINE_DISABLED"})
                continue
            times = [r.get("latest_closed") for r in results.values()]
            if (primary.get("latest_closed") != engine_cutoff
                    or any(r.get("asof") != engine_cutoff for r in results.values())
                    or any(t is not None and int(t) > engine_cutoff for t in times)):
                unavailable.append({"symbol": symbol, "reason": "ENGINE_CUTOFF_NOT_CONFIRMED"})
                proofs[symbol]["engine_status"] = "NOT_CONFIRMED"
                continue
            proofs[symbol]["engine_status"] = "CUTOFF_CONFIRMED"
        except Exception as exc:
            unavailable.append({"symbol": symbol, "reason": ex.sanitize_reason(exc)})
            continue

        poi = ex.build_poi(symbol, results, primary)
        liquidity = ex.build_liquidity(primary)
        events = ex.build_events(primary)
        provenance_records.append({"symbol": symbol, "events": events["events"]})
        chart = ex.build_chart_objects(results, primary)
        analysis = ex.build_analysis(primary, results, cutoff, offset)
        folder = "instruments/" + ex.safe_symbol(symbol)
        files[folder + "/analysis.json"] = ex.json_bytes(ex.snapshot_analysis(analysis, events))
        files[folder + "/analysis.md"] = md_instrument(
            symbol, primary, proofs[symbol], poi, events, analysis, session, offset).encode("utf-8")
        files[folder + "/poi.json"] = ex.json_bytes(poi)
        files[folder + "/liquidity.json"] = ex.json_bytes(liquidity)
        files[folder + "/events.json"] = ex.json_bytes(events)
        files[folder + "/chart_objects.json"] = ex.json_bytes(chart)

        last = primary.get("last_closed_by_tf", {}) or {}
        coverage_tf[symbol] = {
            tf: {"last_closed": last.get(tf),
                 "last_closed_utc": ex.iso_utc(ex.real_utc(last.get(tf), offset)),
                 "last_closed_engine_utc": ex.iso_utc(last.get(tf)),
                 "present": tf in last and last.get(tf) is not None}
            for tf in ex.PROFILE}
        freshness_tf[symbol] = {
            tf: {"last_closed": last.get(tf),
                 "freshness_status": ex.tf_freshness(tf, last.get(tf), engine_cutoff)}
            for tf in ex.PROFILE}
        status = ex.symbol_freshness(primary, engine_cutoff)
        if status == "STALE_FEED":
            stale.append({"symbol": symbol, "latest_closed": primary.get("latest_closed"),
                          "freshness_status": status})
            continue
        exported.append(symbol)
        modes = set()
        mode = (primary.get("ict3", {}) or {}).get("mode")
        if isinstance(mode, str):
            modes.add(mode)
        records.append({"symbol": symbol, "asof": primary.get("asof"),
                        "asof_real_utc": ex.iso_utc(ex.real_utc(primary.get("asof"), offset)),
                        "modes": sorted(modes),
                        "events": events["events"]})

    exported = sorted(exported)
    stale = sorted(stale, key=lambda r: r["symbol"])
    unavailable = sorted(unavailable + [m for m in missing if m["symbol"] not in
                                        {u["symbol"] for u in unavailable}],
                         key=lambda r: r["symbol"])
    identity = {"cutoff": cutoff, "date": session["session_date"],
                "symbols": list(symbols), "broker_offset": offset}
    snapshot_id = "newyork0815_{}_{}_{}".format(
        session["session_date"].replace("-", ""), cutoff,
        hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:10])

    opening_doc = {
        "schema_version": "newyork-opening-m15/1.0",
        "session_date": session["session_date"],
        "snapshot_id": snapshot_id,
        "open_utc_epoch": session["open_utc_epoch"],
        "cutoff_utc_epoch": cutoff,
        "cutoff_new_york": session["cutoff_new_york"],
        "cutoff_guayaquil": session["cutoff_guayaquil"],
        "cutoff_utc": session["cutoff_utc"],
        "cutoff_mt5_clock": mt5_clock(cutoff, offset),
        "broker_clock_offset_seconds": offset,
        "broker_clock": clock,
        "per_symbol": {s: proofs.get(s, {"status": "MISSING", "bars": []}) for s in symbols},
    }
    files["opening_m15.json"] = ex.json_bytes(opening_doc)

    checks = []

    def check(name, passed, detail=""):
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    check("cutoff_matches_new_york_0815", cutoff == session["cutoff_utc_epoch"],
          f"cutoff={cutoff}, expected(08:15 {session['session_date']} America/New_York)="
          f"{session['cutoff_utc_epoch']}")
    check("broker_clock_measured", clock.get("source") == "max_last_tick_time"
          and int(clock.get("symbols_used", 0)) > 0,
          f"source={clock.get('source')} symbols_used={clock.get('symbols_used')}")
    check("opening_bar_all_symbols_accounted", set(proofs) == set(symbols),
          f"verified={len(proofs)}, expected={len(symbols)}")
    check("opening_m15_valid", all(opening_proof_valid(p, cutoff) for p in proofs.values()),
          f"valid={sum(opening_proof_valid(p, cutoff) for p in proofs.values())}")
    check("no_required_pair_missing", not missing and not unavailable and not stale,
          f"missing={len(missing)}, unavailable={len(unavailable)}, stale={len(stale)}")
    check("symbols_all_accounted", len(exported) + len(stale) + len(unavailable) == len(symbols),
          f"exported={len(exported)} stale={len(stale)} unavailable={len(unavailable)} expected={len(symbols)}")
    check("no_bar_after_cutoff", all(
        b.get("close_utc_epoch", 0) == cutoff
        for p in proofs.values() for b in p.get("bars", [])), "both bars close at or before cutoff")
    check("engine_cutoff_confirmed", all(p.get("engine_status") == "CUTOFF_CONFIRMED"
                                        for p in proofs.values()), "engine confirmed for every verified symbol")
    all_auth = [e.get("entry_authorized") for r in records for e in r.get("events", [])]
    check("entry_authorized_preserved_false", all(v is False for v in all_auth),
          f"values={sorted({repr(v) for v in all_auth})}")
    modes = sorted({m for r in records for m in r.get("modes", [])})
    check("mode_observe_only", all(m == ex.EXPECTED_MODE for m in modes) and bool(modes), f"modes={modes}")
    checks.append(ex.lifecycle_provenance_check(files, provenance_records))
    check("no_raw_dump_paths", not any("/raw/" in p or p.endswith(".csv") for p in files),
          "compact bundle without raw OHLC dumps")
    checks.append(ex.compact_size_check(files))
    check("coverage_hook_present", bool(coverage_tf), "coverage_by_symbol_tf present")
    check("freshness_hook_present", bool(freshness_tf), "freshness_by_symbol_tf present")
    ok = all(c["passed"] for c in checks)
    validation = {
        "schema_version": SCHEMA, "snapshot_id": snapshot_id, "session_date": session["session_date"],
        "cutoff": cutoff, "cutoff_utc": session["cutoff_utc"], "checks": checks,
        "ok": ok, "status": "PASS" if ok else "FAIL",
        "note": "Local snapshot validation; publication is a separate, hash-verified step.",
    }
    files["validation.json"] = ex.json_bytes(validation)

    data_quality = {
        "schema_version": SCHEMA, "snapshot_id": snapshot_id,
        "session": session, "broker_clock": clock,
        "broker_clock_offset_seconds": offset, "engine_cutoff": engine_cutoff,
        "engine_cutoff_clock": mt5_clock(cutoff, offset),
        "provider": PROVIDER, "bar_count_engine": getattr(engine, "BAR_COUNT", None),
        "opening_proof_rule": "one unique closed M15 bar, opens cutoff-900 real UTC and closes at cutoff, "
                              "finalized, valid OHLC; no later bar is used for the opening proof",
        "coverage_by_symbol_tf": coverage_tf, "freshness_by_symbol_tf": freshness_tf,
        "symbols_expected": list(symbols), "symbols_verified": exported,
        "symbols_missing": missing, "symbols_unavailable": unavailable, "symbols_stale": stale,
    }
    files["data_quality.json"] = ex.json_bytes(data_quality)

    graph_version = ict3_rules.VERSION
    lines = [
        "# ICT 3.0 · New York 08:15 snapshot",
        "",
        f"- snapshot_id: `{snapshot_id}`",
        f"- session: `{session['session_date']}`",
        f"- open (America/New_York): `{session['open_new_york']}`",
        f"- open (UTC / Ecuador / MT5): `{session['open_utc']}` / `{session['open_guayaquil']}` "
        f"/ `{mt5_clock(session['open_utc_epoch'], offset)}`",
        f"- cutoff (America/New_York): `{session['cutoff_new_york']}`",
        f"- cutoff (UTC / Ecuador / MT5): `{session['cutoff_utc']}` / `{session['cutoff_guayaquil']}` "
        f"/ `{mt5_clock(cutoff, offset)}`",
        f"- broker clock offset: `{offset}` s; engine cutoff: `{engine_cutoff}`",
        f"- symbols: expected={len(symbols)}, verified={len(exported)}, "
        f"missing={len(missing)}, unavailable={len(unavailable)}, stale={len(stale)}",
        f"- validation: **{validation['status']}**",
        f"- trading graph: `{graph_version}`; rule decisions are included per ICT3 event; mode: `OBSERVE_ONLY_NO_ORDER`.",
        "",
        "`opening_m15.json` holds the closed 08:00-08:15 M15 proof for every symbol. "
        "`validation.json` lists every check. London artifacts are untouched.\n",
    ]
    files["snapshot_global.md"] = "\n".join(lines).encode("utf-8")

    if not ex.compact_size_check(files)["passed"] and ok:
        raise ValueError("Final New York payload exceeds the compact bundle limit")

    manifest = {
        "schema_version": SCHEMA,
        "engine_schema_version": sorted({str((json.loads(files[k].decode("utf-8"))).get("engine_schema_version"))
                                        for k in files if k.endswith("/events.json")
                                        and isinstance(json.loads(files[k].decode("utf-8")), dict)}),
        "snapshot_id": snapshot_id,
        "session_date": session["session_date"],
        "market": "New York",
        "open_new_york": session["open_new_york"],
        "open_guayaquil": session["open_guayaquil"],
        "open_utc": session["open_utc"],
        "open_mt5_clock": mt5_clock(session["open_utc_epoch"], offset),
        "snapshot_cutoff_new_york": session["cutoff_new_york"],
        "snapshot_cutoff_guayaquil": session["cutoff_guayaquil"],
        "snapshot_cutoff_utc": session["cutoff_utc"],
        "snapshot_cutoff_mt5_clock": mt5_clock(cutoff, offset),
        "generated_at_utc": ex.iso_utc(cutoff),
        "generated_at_basis": "cutoff (deterministic; not wall clock)",
        "broker_clock_offset_seconds": offset,
        "engine_cutoff": engine_cutoff,
        "engine_revision": str(engine.REVISION),
        "trading_graph": {"rule": graph_version, "source": "ict3_rules.decision_trace",
                          "memory": "GRAFO_TRADING.md", "mode": "OBSERVE_ONLY_NO_ORDER"},
        "engine_mode": modes[0] if len(modes) == 1 else modes,
        "source_repository": SOURCE_REPOSITORY,
        "provider": PROVIDER,
        "symbols_expected": list(symbols),
        "symbols_verified": exported,
        "symbols_missing": missing,
        "symbols_unavailable": unavailable,
        "symbols_stale": stale,
        "validation_status": validation["status"],
        "validation_ok": ok,
        "publication": "PENDING - local snapshot",
    }
    if capture_settings is not None:
        manifest["feed_provenance"] = "CONFIGURED_MT5_JOURNAL"
    manifest.update(build_manifest_files(files, manifest))
    return {"files": files, "manifest": manifest, "validation": validation,
            "snapshot_id": snapshot_id, "offset": offset, "opening": opening_doc,
            "coverage": coverage_tf, "freshness": freshness_tf}


def write_bundle(bundle, out_dir: Path) -> Path:
    if out_dir.exists():
        raise FileExistsError(out_dir)
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    files = {**bundle["files"], "manifest.json": ex.json_bytes(bundle["manifest"])}
    with TemporaryDirectory(prefix=".ict3-ny-", dir=out_dir.parent) as scratch:
        staging = Path(scratch) / out_dir.name
        for relative, data in files.items():
            dest = staging / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
        staging.rename(out_dir)
    return out_dir


def capture_bundle(engine, session, observed_at):
    from diario import connection, mt5

    settings = ex.configured_capture_settings(engine)
    symbols = list(engine.MT5_SYMBOLS)
    with connection(settings):
        opening = collect_opening_context(mt5, symbols, session, observed_at)
    return build_bundle_newyork(engine, symbols, session, observed_at, opening, capture_settings=settings)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(description=(__doc__ or "NY snapshot").splitlines()[0])
    parser.add_argument("--repo", default=str(REPO), help="ICT 3.0 project root")
    parser.add_argument("--date", default=None, help="New York session date YYYY-MM-DD")
    parser.add_argument("--out-root", default=DEFAULT_ROOT, help="relative output root")
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    session_date = args.date or datetime.now(NY).strftime("%Y-%m-%d")
    session = resolve_session(session_date)
    observed_at = int(time.time())
    if observed_at < session["cutoff_utc_epoch"]:
        raise SystemExit("aun no cerro la M15 08:00-08:15 de Nueva York")

    engine = ex.load_engine(str(repo))
    try:
        bundle = capture_bundle(engine, session, observed_at)
    except Exception as exc:
        raise SystemExit(fr.sanitize_reason(exc)) from exc

    out_dir = repo / args.out_root / "snapshots" / session_date / "newyork_0815"
    if out_dir.exists():
        raise SystemExit("el snapshot ya existe; usa otra ruta para conservar inmutabilidad: " + str(out_dir))
    write_bundle(bundle, out_dir)

    m, v = bundle["manifest"], bundle["validation"]
    print("SNAPSHOT", m["snapshot_id"], flush=True)
    print("MANIFEST", (out_dir / "manifest.json").as_posix(), flush=True)
    print("CUTOFF", "NY", m["snapshot_cutoff_new_york"], "EC", m["snapshot_cutoff_guayaquil"],
          "UTC", m["snapshot_cutoff_utc"], "MT5", m["snapshot_cutoff_mt5_clock"], flush=True)
    print("COVERAGE expected", len(m["symbols_expected"]), "verified", len(m["symbols_verified"]),
          "missing", len(m["symbols_missing"]), "unavailable", len(m["symbols_unavailable"]),
          "stale", len(m["symbols_stale"]), flush=True)
    if m["symbols_missing"]:
        print("MISSING", json.dumps(m["symbols_missing"], ensure_ascii=False), flush=True)
    print("VALIDATION", v["status"], "checks", len(v["checks"]),
          "failed", [c["name"] for c in v["checks"] if not c["passed"]], flush=True)
    eur = bundle["opening"].get("per_symbol", {}).get("EURUSD", {})
    if eur.get("bars"):
        bar = eur["bars"][0]
        print("EURUSD opening_M15", "H", bar["high"], "L", bar["low"],
              "close", bar["close"],
              "engine", eur.get("engine_status"), flush=True)
    return 0 if v["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
