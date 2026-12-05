"""Build, validate and publish the current New York +15m snapshot."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import export_newyork as exporter  # noqa: E402
import freshness as fr  # noqa: E402
import publish_newyork  # noqa: E402

NY = ZoneInfo("America/New_York")


def run_current_session(repo=REPO, *, no_publish=False, scheduled=False,
                        now_epoch=None, session_date=None) -> dict:
    """Callable runner shared by CLI and the in-process ICT3 server service."""
    repo = Path(repo).resolve()
    now_epoch = int(time.time()) if now_epoch is None else int(now_epoch)
    now = exporter.datetime.fromtimestamp(now_epoch, NY)
    session_date = session_date or now.date().isoformat()
    if now.date().isoformat() != session_date:
        raise RuntimeError("la fecha de sesión debe corresponder al reloj de Nueva York")
    session = exporter.resolve_session(session_date)
    cutoff = session["cutoff_utc_epoch"]
    if now.weekday() >= 5:
        raise RuntimeError("no se generan snapshots de Nueva York los fines de semana")
    if scheduled and not (cutoff + 60 <= now_epoch < cutoff + 900):
        raise RuntimeError("fuera de la ventana del servidor 08:16-08:30 America/New_York")
    if now_epoch < cutoff:
        raise RuntimeError("la M15 de apertura aun no ha cerrado")

    out_dir = repo / "reports" / "ict3_newyork" / "snapshots" / session_date / "newyork_0815"
    if out_dir.exists():
        manifest_path, validation_path = out_dir / "manifest.json", out_dir / "validation.json"
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            validation = json.loads(validation_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise RuntimeError("el snapshot existente esta incompleto; se conserva inmutable") from exc
        if (manifest.get("session_date") != session_date or validation.get("ok") is not True
                or validation.get("status") != "PASS"):
            raise RuntimeError("el snapshot existente no pasa validacion; se conserva sin publicar")
        result = {"status": "VALIDATED_LOCAL_ONLY", "snapshot_id": manifest.get("snapshot_id"),
                  "session_date": session_date, "validation": "PASS", "snapshot_path": str(out_dir)}
        if no_publish:
            return result
        result = publish_newyork.publish(repo, session_date)
        print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
        return result

    engine = exporter.ex.load_engine(str(repo))
    bundle = exporter.capture_bundle(engine, session, now_epoch)

    exporter.write_bundle(bundle, out_dir)
    manifest, validation = bundle["manifest"], bundle["validation"]
    print("SNAPSHOT", manifest["snapshot_id"], flush=True)
    print("CUTOFF", manifest["snapshot_cutoff_new_york"],
          "EC", manifest["snapshot_cutoff_guayaquil"],
          "UTC", manifest["snapshot_cutoff_utc"], flush=True)
    print("COVERAGE", len(manifest["symbols_verified"]), "/", len(manifest["symbols_expected"]),
          "missing", len(manifest["symbols_missing"]),
          "unavailable", len(manifest["symbols_unavailable"]),
          "stale", len(manifest["symbols_stale"]), flush=True)
    print("VALIDATION", validation["status"],
          "failed", [c["name"] for c in validation["checks"] if not c["passed"]], flush=True)
    if not validation["ok"]:
        raise RuntimeError("validacion fallida; se bloquea la publicacion y latest.json")
    result = {"status": "VALIDATED_LOCAL_ONLY", "snapshot_id": manifest["snapshot_id"],
              "session_date": session_date, "validation": validation["status"],
              "snapshot_path": str(out_dir)}
    if no_publish:
        print(json.dumps(result, ensure_ascii=False), flush=True)
        return result
    result = publish_newyork.publish(repo, session_date)
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=str(REPO))
    parser.add_argument("--no-publish", action="store_true",
                        help="generate and validate locally without pushing to GitHub")
    parser.add_argument("--scheduled", action="store_true",
                        help="run only during the server window 08:16-08:30 New York time")
    args = parser.parse_args(argv)
    try:
        result = run_current_session(args.repo, no_publish=args.no_publish,
                                     scheduled=args.scheduled)
    except Exception as exc:
        raise SystemExit(fr.sanitize_reason(exc)) from exc
    return 0 if result.get("status") in {"PUBLISHED", "SUPERSEDED", "VALIDATED_LOCAL_ONLY"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
