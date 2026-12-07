#!/usr/bin/env python3
"""Prueba puntual 2026-11-26: publica 08:30 solo si PASS y 33 pares M15, y lee en remoto.

Se ejecuta después de la tarea 08:35 y antes de 08:40 Londres. No toca latest.json
ni las tareas recurrentes. Un marcador evita publicar dos veces.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
for entry in (str(HERE), str(HERE.parents[1])):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import opening_m15 as om  # noqa: E402
import publish_london as pub  # noqa: E402
import read_0840 as reader  # noqa: E402

EXPECTED_SYMBOLS = 33
DATE = "2026-11-26"
SHA_MARKER = "publicacion_sha.json"


def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def wait_for_snapshot(folder, seconds=150, step=5):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if (folder / "validation.json").is_file() and (folder / "opening_m15.json").is_file():
            return True
        time.sleep(step)
    return False


def local_ready(repo_root, folder):
    validation = json.loads((folder / "validation.json").read_text(encoding="utf-8"))
    opening = json.loads((folder / "opening_m15.json").read_text(encoding="utf-8"))
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    rows = opening.get("per_symbol", {})
    valid = sum(1 for r in rows.values() if om.proof_valid(r, opening["cutoff_utc_epoch"]))
    ok = (validation.get("status") == "PASS" and validation.get("ok") is True
          and len(rows) == EXPECTED_SYMBOLS and valid == EXPECTED_SYMBOLS
          and len(manifest.get("symbols_exported", [])) == EXPECTED_SYMBOLS)
    return ok, {"validation": validation.get("status"), "symbols": len(rows),
                "valid_pairs": valid, "exported": len(manifest.get("symbols_exported", []))}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Publicación puntual 08:30 y lectura remota")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--date", default=DATE)
    parser.add_argument("--wait-seconds", type=int, default=150)
    args = parser.parse_args(argv)

    repo = Path(args.repo).resolve()
    out_dir = repo / "reports" / "ict3_london" / "lecturas_0840" / args.date
    out_dir.mkdir(parents=True, exist_ok=True)
    evidence_path = out_dir / "evidencia_publicacion.json"
    log = {"started_utc": utc_now(), "date": args.date, "mode": "ONE_OFF_PUBLISH_READ"}

    folder_rel = reader.folder_for(args.date, 30)
    folder = repo / folder_rel
    if not wait_for_snapshot(folder, args.wait_seconds):
        log.update(status="BLOQUEADO", reason="SNAPSHOT_0830_NO_DISPONIBLE")
        (out_dir / "publicacion_intento.json").write_text(
            json.dumps(log, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(log, ensure_ascii=False, indent=2, sort_keys=True))
        return 2

    ready, detail = local_ready(repo, folder)
    log["local_check"] = detail
    if not ready:
        log.update(status="BLOQUEADO", reason="VALIDACION_O_PAR_M15_INCOMPLETO")
        (out_dir / "publicacion_intento.json").write_text(
            json.dumps(log, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(log, ensure_ascii=False, indent=2, sort_keys=True))
        return 2

    sha_path = out_dir / SHA_MARKER
    if sha_path.is_file():
        sha = json.loads(sha_path.read_text(encoding="utf-8"))["sha"]
        log["publication"] = "ALREADY_PUBLISHED_MARKER"
    else:
        try:
            sha = pub.push_folder(
                str(repo), folder_rel,
                f"docs(ict3): publica snapshot 08:30 {args.date} (prueba puntual)")
            sha_path.write_text(json.dumps({"sha": sha, "at_utc": utc_now()}) + "\n",
                                encoding="utf-8", newline="\n")
            log["publication"] = "PUBLISHED_ONCE"
        except Exception as exc:
            log.update(status="BLOQUEADO", reason="PUBLISH_FAILED", detail=str(exc)[:400])
            (out_dir / "publicacion_intento.json").write_text(
                json.dumps(log, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(json.dumps(log, ensure_ascii=False, indent=2, sort_keys=True))
            return 2
    log["sha"] = sha

    published_at = None
    try:
        raw = pub.run(["git", "show", "-s", "--format=%cI", sha], cwd=str(repo)).strip()
        published_at = datetime.fromisoformat(raw).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    except Exception:
        pass
    result = reader.read_report(str(repo), args.date, sha, mode="SCHEDULED", published_at=published_at)
    result["publication_action"] = log["publication"]
    result["local_check"] = detail
    evidence_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    log.update(status="OK" if result["delivery_verdict"] == "ON_TIME_VERIFIED" else "VERIFICACION_FALLIDA",
               finished_utc=utc_now(), manifest=result["manifest_path"],
               snapshot_id=result["snapshot_id"], verdict=result["delivery_verdict"])
    (out_dir / "publicacion_intento.json").write_text(
        json.dumps(log, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(log, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if result["delivery_verdict"] == "ON_TIME_VERIFIED" else 3


if __name__ == "__main__":
    raise SystemExit(main())
