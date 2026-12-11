"""Orquestador diario del snapshot ICT 3.0 de Londres +15m.

La captura y publicación están deshabilitadas hasta verificar la cuenta
aprobada y la procedencia del reloj del broker para la fecha del corte.

Secuencia estricta:
  1. resolve_cutoff (Europe/London, IANA, DST-safe)
  2. freshness real de MT5 + reloj del broker
  3. exportación compacta con offset del broker aplicado
  4. validación local (incluye invariantes y no look-ahead)
  5. commit + push SOLO del snapshot
  6. verificación remota por API
  7. latest.json SOLO tras verificación válida, con commit propio

Sin publicación si cualquier paso falla. Sin credenciales en logs.
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

HERE = Path(__file__).resolve().parent
if __package__:
    from . import export_london, freshness, london_window, publish_london
    from .publication_guard import require_verified_publication
else:
    sys.path.insert(0, str(HERE))
    import freshness
    import london_window
    import publish_london
    import export_london
    from publication_guard import require_verified_publication

BASE = "reports/ict3_london"


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8", newline="\n")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def verified_same_date_clock_evidence(fresh, requested_date, explicit_offset):
    clock = fresh.get("broker_clock") or {}
    system_epoch = clock.get("system_utc_epoch")
    if (clock.get("source") != "max_last_tick_time"
            or not isinstance(clock.get("symbols_used"), int)
            or clock["symbols_used"] < 1
            or clock.get("reference_symbol") not in fresh.get("results", {})
            or int(clock.get("offset_seconds", -1)) != int(explicit_offset)
            or not isinstance(system_epoch, int)):
        raise SystemExit("recuperación requiere evidencia de reloj por tick igual al offset explícito")
    system_date = datetime.fromtimestamp(system_epoch, timezone.utc).date().isoformat()
    if system_date != requested_date:
        raise SystemExit("el reloj vivo debe corresponder a la fecha UTC solicitada")
    return {
        "source": clock["source"],
        "offset_seconds_raw": int(clock["offset_seconds_raw"]),
        "offset_seconds": int(clock["offset_seconds"]),
        "symbols_used": int(clock["symbols_used"]),
        "reference_symbol": clock["reference_symbol"],
        "system_utc_epoch": system_epoch,
        "provenance": "LIVE_TICK_VERIFIED_SAME_DATE",
    }


def run_pytest_invariants():
    tests_dir = HERE / "tests"
    if not tests_dir.is_dir():
        return {"ok": False, "reason": "falta carpeta tests"}
    env = dict(os.environ)
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", str(tests_dir)],
                          capture_output=True, text=True, env=env, cwd=str(tests_dir))
    tail = (proc.stdout + proc.stderr).strip().splitlines()[-6:]
    return {"ok": proc.returncode == 0, "tail": tail}


def build_arg_parser():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--repo", default=os.environ.get("ICT3_ROOT"), help="raíz del repositorio")
    p.add_argument("--date", default=None, help="fecha London YYYY-MM-DD (default: hoy en London)")
    p.add_argument("--offset", type=int, default=None,
                   help="offset del reloj MT5 en segundos (default: medirlo en vivo)")
    p.add_argument("--symbols", default=None, help="lista separada por comas (default: catálogo)")
    p.add_argument("--no-publish", action="store_true", help="generar y validar sin push")
    p.add_argument("--force", action="store_true",
                   help="no permite reemplazar un snapshot existente")
    p.add_argument("--historical-recovery", action="store_true",
                   help="crear un intento histórico exclusivamente local")
    return p


def local_historical_recovery(args):
    if not args.no_publish or not args.date or args.offset is None:
        raise SystemExit("recuperación requiere --no-publish, --date y --offset histórico explícito")
    if not args.repo:
        raise SystemExit("--repo o ICT3_ROOT es obligatorio")
    repo = Path(args.repo).resolve()
    if not (repo / ".git").is_dir() and not (repo / ".git").is_file():
        raise SystemExit("la ruta no es un repositorio git: " + str(repo))
    cutoff_info = london_window.resolve_cutoff(args.date)
    cutoff = int(cutoff_info["cutoff_utc_epoch"])
    generated_at = int(datetime.now(timezone.utc).timestamp())
    if not cutoff_info["is_london_open_day"] or generated_at <= cutoff:
        raise SystemExit("el corte histórico debe ser hábil y haber transcurrido")
    if not 0 <= args.offset <= 21600:
        raise SystemExit("offset del broker fuera de rango plausible")

    attempt = "local_recovery_" + uuid4().hex
    snapshot_dir = repo / BASE / "snapshots" / args.date / attempt
    engine = export_london.load_local_recovery_engine(str(repo))
    settings = engine.config()
    symbols = ([s.strip() for s in args.symbols.split(",") if s.strip()]
               if args.symbols else list(engine.MT5_SYMBOLS))
    if not symbols:
        raise SystemExit("se requiere al menos un símbolo")
    with engine.connection(settings):
        fresh = freshness.build_report(
            engine.mt5, cutoff, symbols, max_bars=5000, interpretation="compensate",
            clock_source="ticks")
    cutoff_date = datetime.fromtimestamp(cutoff, timezone.utc).date().isoformat()
    clock_evidence = verified_same_date_clock_evidence(fresh, cutoff_date, args.offset)
    if datetime.fromtimestamp(generated_at, timezone.utc).date().isoformat() != cutoff_date:
        raise SystemExit("la generación y la evidencia de reloj deben compartir fecha UTC")
    metadata = {
        "kind": "LOCAL_HISTORICAL_RECOVERY",
        "publication": "DISABLED",
        "broker_clock_provenance": "LIVE_TICK_VERIFIED_SAME_DATE",
        "broker_clock_offset_seconds": args.offset,
        "broker_clock_evidence": clock_evidence,
        "generated_at_utc": generated_at,
        "snapshot_cutoff_utc": cutoff,
        "attempt": attempt,
    }
    invariants = run_pytest_invariants()
    if not invariants["ok"]:
        raise SystemExit("tests de invariantes fallidos; no se guarda")
    run_log = export_london.json_bytes({
        "started_at": export_london.iso_utc(generated_at),
        "recovery": metadata,
        "invariants": invariants,
    })
    bundle = export_london.build_bundle(
        engine, cutoff=cutoff, london_date=args.date, out_dir=str(snapshot_dir),
        symbols=symbols, generated_at=generated_at, broker_offset=args.offset,
        extra_files={"freshness_report.json": export_london.json_bytes(fresh),
                     "recovery_metadata.json": export_london.json_bytes(metadata),
                     "run_log.json": run_log},
        fail_on_account_error=True)
    if not bundle["manifest"]["symbols_exported"] and not bundle["manifest"]["symbols_stale"]:
        raise SystemExit("ningún símbolo contiene datos; no se guarda")
    if not bundle["validation"]["ok"]:
        raise SystemExit("validación del bundle fallida; no se guarda")
    export_london.write_bundle(bundle)
    print("LOCAL_HISTORICAL_RECOVERY", str(snapshot_dir), flush=True)
    return 0


def main(argv=None):
    args = build_arg_parser().parse_args(argv)
    if args.historical_recovery:
        return local_historical_recovery(args)
    require_verified_publication()
    if not args.repo:
        raise SystemExit("--repo o ICT3_ROOT es obligatorio")
    repo = Path(args.repo).resolve()
    if not (repo / ".git").is_dir() and not (repo / ".git").is_file():
        raise SystemExit("la ruta no es un repositorio git: " + str(repo))

    london_date = args.date or datetime.now(london_window._zone("Europe/London")).strftime("%Y-%m-%d")
    cutoff_info = london_window.resolve_cutoff(london_date)
    cutoff = int(cutoff_info["cutoff_utc_epoch"])
    if not cutoff_info["is_london_open_day"]:
        raise SystemExit("fecha no hábil en Londres: " + london_date)

    # DST-safe guard for the two scheduled triggers (07:20 and 08:20 UTC).
    # In BST the early trigger is already past 08:15 London; in GMT it is not.
    now_london = datetime.now(london_window._zone("Europe/London"))
    if (now_london.strftime("%Y-%m-%d") == london_date
            and (now_london.hour * 60 + now_london.minute) < 8 * 60 + 15):
        print("TOO_EARLY", now_london.isoformat(), "cutoff local 08:15 no alcanzado", flush=True)
        return 3

    snapshot_dir = repo / BASE / "snapshots" / london_date / "london_0815"
    if os.path.lexists(snapshot_dir):
        raise SystemExit("el snapshot ya existe y no se reemplaza: " + str(snapshot_dir))

    log = {"started_at": now_iso(), "date": london_date, "cutoff": cutoff,
           "cutoff_london": cutoff_info["cutoff_london_iso"],
           "cutoff_guayaquil": cutoff_info["cutoff_guayaquil_iso"],
           "steps": []}

    def step(name, status, detail=None):
        record = {"step": name, "status": status, "at": now_iso()}
        if detail is not None:
            record["detail"] = detail
        log["steps"].append(record)
        print(name, status, json.dumps(detail, ensure_ascii=False)[:400] if detail else "", flush=True)

    # --- P1: frescura y reloj ---
    mt5 = freshness.connect_mt5()
    try:
        symbols = ([s.strip() for s in args.symbols.split(",") if s.strip()]
                   if args.symbols else None)
        if symbols is None:
            found = mt5.symbols_get()
            # catálogo real del motor, no todos los símbolos del terminal
            sys.path.insert(0, str(repo))
            from motor_smc.instrumentos import MT5_SYMBOLS
            symbols = list(MT5_SYMBOLS)
        fresh = freshness.build_report(
            mt5, cutoff, symbols, max_bars=5000, interpretation="compensate",
            clock_offset_override=args.offset,
            clock_source="ticks" if args.offset is None else "operator_override")
    finally:
        mt5.shutdown()
    offset = int(fresh["broker_clock_offset_seconds"])
    log["broker_clock_offset_seconds"] = offset
    step("freshness", "ok", {"offset": offset, "symbols": len(symbols),
                              "statuses": sorted({v.get("freshness_status")
                                                  for s in fresh["results"].values()
                                                  for v in s.values()
                                                  if isinstance(v, dict)})})
    if offset == 0 and args.offset is None:
        src = (fresh.get("broker_clock") or {}).get("source")
        raise SystemExit(
            "reloj del broker midido como 0 s (fuente=" + str(src) + "); "
            "esto produciria un snapshot dos horas atrasado. "
            "Verifica MT5 o pasa --offset 0 explicitamente si es correcto.")
    if offset < 0 or offset > 21600:
        raise SystemExit("offset del broker fuera de rango plausible: " + str(offset))

    inv = run_pytest_invariants()
    step("invariants", "ok" if inv["ok"] else "FAIL", inv.get("tail"))
    if not inv["ok"]:
        raise SystemExit("tests de invariantes fallidos; no se publica")
    run_log = export_london.json_bytes(log)

    # --- P2/P3: exportación ---
    engine = export_london.load_engine(str(repo))
    extra = {
        "freshness_report.json": export_london.json_bytes(fresh),
        "run_log.json": run_log,
    }
    bundle = export_london.build_bundle(
        engine, cutoff=cutoff, london_date=london_date, out_dir=str(snapshot_dir),
        symbols=symbols, broker_offset=offset, extra_files=extra)
    manifest = bundle["manifest"]
    validation = bundle["validation"]
    step("export", "ok" if validation["ok"] else "FAIL",
         {"snapshot_id": manifest["snapshot_id"], "files": manifest["file_count"],
          "validation": validation["status"]})
    if not validation["ok"]:
        raise SystemExit("validación del bundle fallida; no se publica")
    export_london.write_bundle(bundle)

    if args.no_publish:
        step("publish", "SKIPPED", {"reason": "--no-publish"})
        return 0

    # --- P3: publicación remota del snapshot únicamente ---
    rel_snapshot = snapshot_dir.relative_to(repo).as_posix()
    sha = publish_london.push_folder(
        str(repo), rel_snapshot,
        "docs(ict3): snapshot Londres +15m " + london_date + " (" + manifest["snapshot_id"] + ")")
    step("push", "ok", {"sha": sha})

    result = publish_london.verify(str(repo), rel_snapshot, sha)
    step("remote_verify", "ok" if result["ok"] else "FAIL",
         {"files_checked": result["files_checked"], "errors": result["errors"][:5],
          "sha": sha})
    if not result["ok"]:
        raise SystemExit("verificación remota fallida; latest.json no se actualiza")

    # --- latest.json: solo tras publicación válida ---
    latest_path = repo / BASE / "latest.json"
    if latest_path.exists() and read_json(latest_path).get("london_date", "") > london_date:
        step("latest", "SKIPPED", {"reason": "a newer validated snapshot is already indexed"})
        return 0
    latest = {
        "status": "VALIDATED",
        "validation_status": validation["status"],
        "files_verified": result["files_checked"],
        "snapshot_id": manifest["snapshot_id"],
        "london_date": london_date,
        "snapshot_cutoff_utc": cutoff,
        "snapshot_cutoff_utc_iso": manifest["snapshot_cutoff_utc_iso"],
        "snapshot_cutoff_london": manifest["snapshot_cutoff_london"],
        "snapshot_cutoff_guayaquil": manifest["snapshot_cutoff_guayaquil"],
        "path": rel_snapshot,
        "manifest": rel_snapshot + "/manifest.json",
        "verified_commit": sha,
        "verified_at_utc": now_iso(),
        "engine_mode": manifest["engine_mode"],
        "broker_clock_offset_seconds": offset,
    }
    write_json(latest_path, latest)
    publish_london.push_folder(
        str(repo), [BASE + "/latest.json", rel_snapshot + "/run_log.json"],
        "docs(ict3): actualiza latest.json al snapshot validado " + london_date)
    step("latest", "ok", {"path": BASE + "/latest.json", "snapshot_id": manifest["snapshot_id"]})

    print("RESULT", json.dumps({"ok": True, "sha": sha, "snapshot_id": manifest["snapshot_id"],
                                "cutoff": cutoff, "offset": offset}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
