#!/usr/bin/env python3
"""Lectura 08:40 del paquete Londres 08:30 publicado, con evidencia de horario.

Modo READ_TEST: prueba del flujo de lectura; NO acredita entrega a tiempo.
Modo SCHEDULED: exige publicación de la misma sesión antes de las 08:40 Londres.
No modifica tareas, latest.json, MT5, alertas ni órdenes.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
for entry in (str(HERE), str(HERE.parents[1])):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import london_window as lw  # noqa: E402
import publish_london as pub  # noqa: E402


def folder_for(date, minute):
    return f"reports/ict3_london/snapshots/{date}/london_08{minute:02d}"


def commit_time(sha):
    req = urllib.request.Request(
        f"{pub.API}/repos/{pub.REPO_SLUG}/commits/{sha}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "ict3-0840-reader"})
    with urllib.request.urlopen(req, timeout=30) as response:
        doc = json.loads(response.read().decode("utf-8"))
    return doc["commit"]["committer"]["date"]


def parse_iso(value):
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())


def read_report(repo_root, date, sha, *, minute=30, mode="READ_TEST", published_at=None):
    if minute != 30:
        raise ValueError("EL informe 08:40 lee el paquete 08:30; solo minute=30")
    if mode not in ("READ_TEST", "SCHEDULED"):
        raise ValueError("mode must be READ_TEST or SCHEDULED")
    folder = folder_for(date, minute)
    verification = pub.verify(repo_root, folder, sha)
    manifest = json.loads(pub.remote_bytes(folder + "/manifest.json", sha))
    validation = json.loads(pub.remote_bytes(folder + "/validation.json", sha))
    opening = json.loads(pub.remote_bytes(folder + "/opening_m15.json", sha))
    published_iso = published_at if published_at is not None else commit_time(sha)
    published_epoch = parse_iso(published_iso)
    deadline = int(lw.resolve_cutoff(date, minute=40)["cutoff_utc_epoch"])
    on_time = published_epoch < deadline
    rows = opening.get("per_symbol", {})
    result = {
        "schema_version": "ict3-london-0840-read/1.0",
        "mode": mode,
        "entry_authorized": False,
        "read_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "london_date": date,
        "source_folder": folder,
        "source_minute": minute,
        "manifest_path": verification["raw_manifest"],
        "commit_sha": sha,
        "snapshot_id": manifest.get("snapshot_id"),
        "manifest_ok": verification["ok"],
        "files_checked": verification["files_checked"],
        "hash_errors": verification["errors"],
        "validation_status": validation.get("status"),
        "validation_ok": validation.get("ok") is True,
        "symbols_in_opening_proof": len(rows),
        "symbols_exported": len(manifest.get("symbols_exported", [])),
        "published_at_utc": published_iso,
        "deadline_utc_epoch": deadline,
        "deadline_london": lw.resolve_cutoff(date, minute=40)["cutoff_london_iso"],
        "published_before_deadline": on_time,
        "delivery_verdict": (
            "READ_TEST_ONLY" if mode == "READ_TEST" else
            "ON_TIME_VERIFIED" if on_time and verification["ok"] and validation.get("ok") is True else
            "ON_TIME_NOT_VERIFIED"),
    }
    return result


def write_report(result, repo_root):
    out = Path(repo_root) / "reports" / "ict3_london" / "lecturas_0840" / result["london_date"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "lectura.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    lines = [
        f"# Informe 08:40 · lectura del paquete 08:30 · {result['london_date']}", "",
        f"- Modo: **{result['mode']}** (`entry_authorized=false`).",
        f"- Ruta consultada: `reports/ict3_london/snapshots/{result['london_date']}/london_0830`.",
        f"- Manifiesto leído: {result['manifest_path']}",
        f"- Commit: `{result['commit_sha']}`; snapshot_id: `{result['snapshot_id']}`.",
        f"- Manifiesto/tokens: remote_ok={result['manifest_ok']}, archivos={result['files_checked']}, errores={result['hash_errors']}.",
        f"- Validación remota: status={result['validation_status']}, ok={result['validation_ok']}.",
        f"- Símbolos: {result['symbols_exported']} exportados, {result['symbols_in_opening_proof']} con prueba M15.",
        f"- Publicado: {result['published_at_utc']}; corte 08:40 Londres: {result['deadline_london']}.",
        f"- Antes de 08:40: {result['published_before_deadline']}.",
        f"- Veredicto: **{result['delivery_verdict']}**.", "",
        "Regla: la entrega a tiempo solo se acredita en modo `SCHEDULED` si el paquete de la misma",
        "sesión se publicó antes de las 08:40 de Londres y el informe registra que lo leyó con",
        "validación PASS. Esta prueba de lectura no sustituye esa verificación.",
    ]
    (out / "INFORME.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description="Lectura 08:40 del paquete 08:30 publicado")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--date", required=True)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--minute", type=int, choices=(30,), default=30)
    parser.add_argument("--mode", choices=("READ_TEST", "SCHEDULED"), default="READ_TEST")
    parser.add_argument("--published-at", default=None,
                        help="ISO UTC para prueba determinista; por defecto se consulta GitHub")
    args = parser.parse_args(argv)
    result = read_report(args.repo, args.date, args.sha, minute=args.minute,
                         mode=args.mode, published_at=args.published_at)
    out = write_report(result, args.repo)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    print("OUTPUT", out)
    return 0 if result["manifest_ok"] and result["validation_ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
