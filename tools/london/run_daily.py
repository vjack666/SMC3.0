"""Orquestador diario del snapshot ICT 3.0 de Londres +15m.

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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import freshness           # noqa: E402
import london_window       # noqa: E402
import publish_london      # noqa: E402
import export_london       # noqa: E402
import opening_m15          # noqa: E402

BASE = "reports/ict3_london"


def previous_comparable_watchlist(repo, london_date, cutoff_minute=15):
    """Read watchlist.json from the previous London session, if it exists."""
    try:
        previous_day = london_window.previous_london_session(london_date)
    except Exception:
        return None
    path = (repo / BASE / "snapshots" / previous_day / f"london_08{cutoff_minute:02d}" / "watchlist.json")
    if not path.is_file():
        return None
    try:
        return read_json(path)
    except (OSError, ValueError):
        return None


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8", newline="\n")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def run_pytest_invariants():
    tests_dir = HERE / "tests"
    if not tests_dir.is_dir():
        return {"ok": False, "reason": "falta carpeta tests"}
    env = dict(os.environ)
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", str(tests_dir)],
                          capture_output=True, text=True, env=env, cwd=str(tests_dir))
    tail = (proc.stdout + proc.stderr).strip().splitlines()[-6:]
    return {"ok": proc.returncode == 0, "tail": tail}


def _checked_existing(snapshot_dir, date, cutoff):
    """Reuse only a complete and unmodified local snapshot of this cut."""
    manifest = read_json(snapshot_dir / "manifest.json")
    validation = read_json(snapshot_dir / "validation.json")
    if (manifest.get("london_date") != date or manifest.get("snapshot_cutoff_utc") != cutoff
            or manifest.get("validation_ok") is not True or manifest.get("validation_status") != "PASS"
            or validation.get("ok") is not True or validation.get("status") != "PASS"):
        raise SystemExit("snapshot existente no validado para el corte solicitado")
    entries = manifest.get("files") or []
    names = {e["path"] for e in entries}
    if (len(entries) != manifest.get("file_count") or len(names) != len(entries)
            or "validation.json" not in names):
        raise SystemExit("manifiesto local incompleto")
    for e in entries:
        target = (snapshot_dir / e["path"]).resolve()
        if not target.is_relative_to(snapshot_dir.resolve()):
            raise SystemExit("ruta de snapshot fuera de alcance")
        raw = export_london.lf_normalize(target.read_bytes())
        if len(raw) != e["bytes"] or export_london.sha256_lf(raw) != e["sha256"]:
            raise SystemExit("hash local no coincide: " + e["path"])
    allowed_extra = {"manifest.json", "run_log.json"}
    found = {f.relative_to(snapshot_dir).as_posix() for f in snapshot_dir.rglob("*") if f.is_file()}
    if found - names - allowed_extra:
        raise SystemExit("snapshot contiene archivos ajenos al manifiesto")
    return manifest, validation


def scheduled_reason(now_epoch, cutoff):
    if now_epoch < cutoff:
        return "TOO_EARLY"
    if now_epoch >= cutoff + 30 * 60:
        return "OUTSIDE_SCHEDULE_WINDOW"
    return None


def latest_index_eligible(cutoff_minute):
    """Only the canonical first closed M15 cut may move latest.json."""
    return cutoff_minute == 15


def build_arg_parser():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--repo", default=os.environ.get("ICT3_ROOT"), help="raíz del repositorio")
    p.add_argument("--date", default=None, help="fecha London YYYY-MM-DD (default: hoy en London)")
    p.add_argument("--offset", type=int, default=None,
                   help="offset del reloj MT5 en segundos (default: medirlo en vivo)")
    p.add_argument("--symbols", default=None, help="lista separada por comas (default: catálogo)")
    p.add_argument("--no-publish", action="store_true", help="generar y validar sin push")
    p.add_argument("--scheduled", action="store_true", help="limitar al horario activo del corte")
    p.add_argument("--force", action="store_true", help="permitir regenerar un snapshot existente")
    p.add_argument("--cutoff-minute", type=int, choices=(15, 30), default=15)
    return p


def main(argv=None):
    args = build_arg_parser().parse_args(argv)
    if not args.repo:
        raise SystemExit("--repo o ICT3_ROOT es obligatorio")
    repo = Path(args.repo).resolve()
    if not (repo / ".git").is_dir():
        raise SystemExit("la ruta no es un repositorio git: " + str(repo))

    london_date = args.date or datetime.now(london_window._zone("Europe/London")).strftime("%Y-%m-%d")
    cutoff_info = london_window.resolve_cutoff(london_date, minute=args.cutoff_minute)
    cutoff = int(cutoff_info["cutoff_utc_epoch"])
    if not cutoff_info["is_london_open_day"]:
        raise SystemExit("fecha no hábil en Londres: " + london_date)

    # DST-safe guard for the two scheduled triggers (07:20 and 08:20 UTC).
    # In BST the early trigger is already past 08:15 London; in GMT it is not.
    now_london = datetime.now(london_window._zone("Europe/London"))
    if (args.cutoff_minute == 30 and london_date != now_london.date().isoformat()
            and args.offset is None):
        raise SystemExit("Historical 08:30 export requires a date-verified --offset.")
    if now_london.timestamp() < cutoff:
        print("TOO_EARLY", now_london.isoformat(), cutoff_info["cutoff_london_iso"], flush=True)
        return 3

    if args.scheduled and scheduled_reason(now_london.timestamp(), cutoff):
        print("OUTSIDE_SCHEDULE_WINDOW", now_london.isoformat(), flush=True)
        return 0

    snapshot_dir = repo / BASE / "snapshots" / london_date / f"london_08{args.cutoff_minute:02d}"
    reuse = snapshot_dir.exists() and not args.force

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

    if reuse:
        manifest, validation = _checked_existing(snapshot_dir, london_date, cutoff)
        offset = int(manifest["broker_clock_offset_seconds"])
        step("export", "REUSED_VALIDATED", {"snapshot_id": manifest["snapshot_id"]})
    else:
        # --- P1: frescura y reloj ---
        engine = export_london.load_engine(str(repo))
        settings = export_london.configured_capture_settings(engine)
        from diario import connection, mt5

        captured_at = now_iso()
        log["captured_at_utc"] = captured_at
        opening_proofs = None
        symbols = ([s.strip() for s in args.symbols.split(",") if s.strip()]
                   if args.symbols else list(engine.MT5_SYMBOLS))
        with connection(settings):
            fresh = freshness.build_report(
                mt5, cutoff, symbols, max_bars=5000, interpretation="compensate",
                clock_offset_override=args.offset,
                clock_source="ticks" if args.offset is None else "operator_override")
            if args.cutoff_minute == 30:
                observed_at = int(datetime.now(timezone.utc).timestamp())
                opening_proofs = {s: opening_m15.collect(
                    mt5, s, cutoff, int(fresh["broker_clock_offset_seconds"]), observed_at
                ) for s in symbols}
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

        # --- P2/P3: exportación ---
        extra = {"freshness_report.json": export_london.json_bytes(fresh)}
        previous = previous_comparable_watchlist(repo, london_date, args.cutoff_minute)
        _, bundle = export_london.export_snapshot(
            engine, cutoff=cutoff, london_date=london_date, out_dir=str(snapshot_dir),
            symbols=symbols, generated_at=int(datetime.now(timezone.utc).timestamp()),
            broker_offset=offset, extra_files=extra,
            previous_watchlist=previous, cutoff_minute=args.cutoff_minute,
            opening_proofs=opening_proofs, capture_settings=settings)
        manifest = bundle["manifest"]
        step("watchlist", "ok",
             {"baseline": previous.get("cutoff_utc") if previous else "BASELINE_UNAVAILABLE",
              "scenarios": len(read_json(snapshot_dir / "watchlist.json")["scenarios"])})
        validation = bundle["validation"]
        validated_at = now_iso()
        log["validated_at_utc"] = validated_at
        manifest["captured_at_utc"] = captured_at
        manifest["validated_at_utc"] = validated_at
        write_json(snapshot_dir / "manifest.json", manifest)
        step("export", "ok" if validation["ok"] else "FAIL",
             {"snapshot_id": manifest["snapshot_id"], "files": manifest["file_count"],
              "validation": validation["status"]})
        if not validation["ok"]:
            raise SystemExit("validación del bundle fallida; no se publica")

    # --- P5: invariantes ---
    inv = run_pytest_invariants()
    step("invariants", "ok" if inv["ok"] else "FAIL", inv.get("tail"))
    if not inv["ok"]:
        raise SystemExit("tests de invariantes fallidos; no se publica")

    if not (snapshot_dir / "run_log.json").is_file() or not reuse:
        write_json(snapshot_dir / "run_log.json", log)
    if "run_log_note" not in manifest:
        manifest["run_log_note"] = "run_log.json se genera tras el hash y no esta incluido en files[]."
        write_json(snapshot_dir / "manifest.json", manifest)

    if args.no_publish:
        step("publish", "SKIPPED", {"reason": "--no-publish"})
        return 0

    # --- P3: publicación remota del snapshot únicamente ---
    rel_snapshot = snapshot_dir.relative_to(repo).as_posix()
    approved_snapshot_paths = publish_london.validated_snapshot_paths(repo, rel_snapshot)
    sha = publish_london.push_folder(
        str(repo), approved_snapshot_paths,
        f"docs(ict3): snapshot Londres +{args.cutoff_minute}m " + london_date + " (" + manifest["snapshot_id"] + ")")
    published_at = now_iso()
    step("push", "ok", {"sha": sha})

    result = publish_london.verify(str(repo), rel_snapshot, sha)
    snapshot_verified_at = now_iso()
    step("remote_verify", "ok" if result["ok"] else "FAIL",
         {"files_checked": result["files_checked"], "errors": result["errors"][:5],
          "sha": sha})
    if not result["ok"]:
        raise SystemExit("verificación remota fallida; latest.json no se actualiza")

    # The canonical consumer pointer is only for the first closed M15 cut.
    # The 08:30 cut has its own immutable path and must never replace 08:15.
    if not latest_index_eligible(args.cutoff_minute):
        step("latest", "SKIPPED", {"reason": "08:30 snapshots have an independent publication contract"})
        write_json(snapshot_dir / "run_log.json", log)
        return 0

    # --- latest.json: solo tras publicación válida ---
    latest_path = repo / BASE / "latest.json"
    old_pointer = read_json(latest_path) if latest_path.exists() else {}
    if (old_pointer.get("london_date", ""), old_pointer.get("snapshot_cutoff_utc") or 0) > (london_date, cutoff):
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
        "captured_at_utc": manifest.get("captured_at_utc"),
        "generated_at_utc": manifest["generated_at_utc_iso"],
        "validated_at_utc": manifest.get("validated_at_utc"),
        "published_at_utc": published_at,
        "snapshot_remote_verified_at_utc": snapshot_verified_at,
        "engine_mode": manifest["engine_mode"],
        "broker_clock_offset_seconds": offset,
    }
    write_json(latest_path, latest)
    latest_sha = publish_london.push_folder(
        str(repo), BASE + "/latest.json",
        "docs(ict3): actualiza latest.json al snapshot validado " + london_date)
    remote_latest = publish_london.remote_bytes(BASE + "/latest.json", latest_sha)
    if json.loads(remote_latest) != latest:
        step("latest", "FAIL", {"reason": "remote latest.json no coincide con el puntero validado"})
        raise SystemExit("verificacion remota de latest.json fallida")
    latest_verified_at = now_iso()
    step("latest", "ok", {"path": BASE + "/latest.json", "snapshot_id": manifest["snapshot_id"],
                            "commit": latest_sha, "remote_verified_at_utc": latest_verified_at})
    log["latest_pointer_commit"] = latest_sha
    log["latest_pointer_remote_verified_at_utc"] = latest_verified_at
    write_json(snapshot_dir / "run_log.json", log)

    print("RESULT", json.dumps({"ok": True, "sha": sha, "snapshot_id": manifest["snapshot_id"],
                                "cutoff": cutoff, "offset": offset}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
