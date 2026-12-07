import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prueba_publicacion_0830 as pubtest
import prueba_lectura_0840_real as realtest
import read_0840 as reader

DAY = "2026-11-26"
SHA = "abc123"


def make_ok(opening, validation, manifest):
    folder = opening.parent
    folder.mkdir(parents=True, exist_ok=True)
    rows = {}
    for i in range(33):
        sym = f"SYM{i:02d}"
        bars = []
        for opening_epoch in (1795680000, 1795680900):
            opened = datetime.fromtimestamp(opening_epoch, timezone.utc).isoformat().replace("+00:00", "Z")
            closed = datetime.fromtimestamp(opening_epoch + 900, timezone.utc).isoformat().replace("+00:00", "Z")
            bars.append({"open": 1.0, "high": 1.2, "low": 0.9, "close": 1.1, "finalized": True,
                         "open_utc_epoch": opening_epoch, "close_utc_epoch": opening_epoch + 900,
                         "open_utc": opened, "close_utc": closed})
        rows[sym] = {"status": "VERIFIED", "engine_status": "CUTOFF_CONFIRMED", "bars": bars}
    opening.write_text(json.dumps({"cutoff_utc_epoch": 1795681800, "per_symbol": rows}), encoding="utf-8")
    validation.write_text(json.dumps({"status": "PASS", "ok": True}), encoding="utf-8")
    manifest.write_text(json.dumps({"snapshot_id": "snap_ok", "symbols_exported": list(rows)}), encoding="utf-8")


def test_local_ready_requires_pass_and_33_pairs(tmp_path):
    folder = tmp_path / "snap"
    make_ok(folder / "opening_m15.json", folder / "validation.json", folder / "manifest.json")
    ok, detail = pubtest.local_ready(tmp_path, folder)
    assert ok is True and detail["symbols"] == 33 and detail["valid_pairs"] == 33
    opening = json.loads((folder / "opening_m15.json").read_text(encoding="utf-8"))
    opening["per_symbol"]["SYM00"]["bars"][0]["finalized"] = False
    (folder / "opening_m15.json").write_text(json.dumps(opening), encoding="utf-8")
    ok, detail = pubtest.local_ready(tmp_path, folder)
    assert ok is False and detail["valid_pairs"] == 32


def test_real_0840_accepts_matching_evidence(tmp_path, monkeypatch):
    out = tmp_path / "reports" / "ict3_london" / "lecturas_0840" / DAY
    out.mkdir(parents=True)
    evidence = {"commit_sha": SHA, "snapshot_id": "snap_ok", "source_folder": "reports/x/london_0830",
                "published_at_utc": "2026-11-26T07:50:00Z", "delivery_verdict": "ON_TIME_VERIFIED",
                "manifest_path": "https://example/manifest.json"}
    (out / "evidencia_publicacion.json").write_text(json.dumps(evidence), encoding="utf-8")
    (out / "publicacion_sha.json").write_text(json.dumps({"sha": SHA}), encoding="utf-8")
    read_back = {**evidence, "manifest_ok": True, "validation_ok": True,
                 "delivery_verdict": "ON_TIME_VERIFIED"}
    monkeypatch.setattr(reader, "read_report", lambda *a, **k: read_back)
    code = realtest.main(["--repo", str(tmp_path), "--date", DAY])
    final = json.loads((out / "cotejo_final.json").read_text(encoding="utf-8"))
    assert code == 0 and final["verdict"] == "ENTREGA_A_TIEMPO_VERIFICADA"
    assert "snap_ok" in (out / "VEREDICTO_ENTREGA.md").read_text(encoding="utf-8")


def test_real_0840_reports_missing_evidence(tmp_path):
    code = realtest.main(["--repo", str(tmp_path), "--date", DAY])
    final = json.loads((tmp_path / "reports" / "ict3_london" / "lecturas_0840" / DAY /
                        "cotejo_final.json").read_text(encoding="utf-8"))
    assert code == 2 and final["verdict"] == "FALTA_EVIDENCIA"
    assert "EVIDENCIA_PUBLICACION_PREVIA_A_0840" in final["missing"]
