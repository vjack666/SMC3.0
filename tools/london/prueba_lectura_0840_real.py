#!/usr/bin/env python3
"""Ejecución real de las 08:40: lee el paquete publicado y coteja ambas evidencias.

Se programa una sola vez el 2026-11-26 a las 03:40 Ecuador (08:40 GMT).
No modifica tareas, latest.json ni horarios existentes.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
for entry in (str(HERE), str(HERE.parents[1])):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import read_0840 as reader  # noqa: E402


def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Lectura real 08:40 y cotejo de evidencias")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--date", default="2026-11-26")
    args = parser.parse_args(argv)

    repo = Path(args.repo).resolve()
    out_dir = repo / "reports" / "ict3_london" / "lecturas_0840" / args.date
    evidence_path = out_dir / "evidencia_publicacion.json"
    sha_path = out_dir / reader.SHA_MARKER if hasattr(reader, "SHA_MARKER") else out_dir / "publicacion_sha.json"
    record_path = out_dir / "lectura_real_0840.json"
    verdict_path = out_dir / "VEREDICTO_ENTREGA.md"
    out_dir.mkdir(parents=True, exist_ok=True)

    result = {"at_utc": utc_now(), "date": args.date, "mode": "SCHEDULED_REAL_0840"}
    missing = []
    if not evidence_path.is_file() or not sha_path.is_file():
        missing.append("EVIDENCIA_PUBLICACION_PREVIA_A_0840")
        sha = None
        evidence = None
    else:
        evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        sha = json.loads(sha_path.read_text(encoding="utf-8"))["sha"]
        if evidence.get("commit_sha") != sha:
            missing.append("SHA_DE_EVIDENCIA_DISTINTO_AL_MARCADOR")
        if evidence.get("delivery_verdict") != "ON_TIME_VERIFIED":
            missing.append("EVIDENCIA_PREVIA_NO_ERA_ON_TIME_VERIFIED")
        read_result = reader.read_report(
            str(repo), args.date, sha, mode="SCHEDULED",
            published_at=evidence.get("published_at_utc"))
        result["read"] = read_result
        record_path.write_text(
            json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n")
        if read_result.get("snapshot_id") != evidence.get("snapshot_id"):
            missing.append("SNAPSHOT_ID_DISTINTO")
        if read_result.get("source_folder") != evidence.get("source_folder"):
            missing.append("RUTA_LEIDA_DISTINTA")
        if not read_result.get("manifest_ok") or not read_result.get("validation_ok"):
            missing.append("LECTURA_REMOTA_FALLIDA")

    passed = not missing
    result["missing"] = missing
    result["verdict"] = "ENTREGA_A_TIEMPO_VERIFICADA" if passed else "FALTA_EVIDENCIA"
    if not missing:
        result["snapshot_id"] = evidence["snapshot_id"]
        result["manifest"] = evidence["manifest_path"]
        result["sha"] = sha
    (out_dir / "cotejo_final.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    lines = [
        f"# Veredicto de entrega a tiempo · {args.date}", "",
        f"- Hora UTC del cotejo: {result['at_utc']}.",
        f"- Veredicto: **{result['verdict']}**.",
        f"- SHA: `{result.get('sha')}`.",
        f"- Manifiesto: {result.get('manifest')}.",
        f"- snapshot_id: `{result.get('snapshot_id')}`.", "",
        "Se declara entrega a tiempo solo con evidencia de publicación/lectura remota anterior a 08:40",
        "y con la ejecución real de las 08:40 leyendo el mismo paquete. Faltas: " + (", ".join(missing) if missing else "ninguna"),
    ]
    verdict_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
