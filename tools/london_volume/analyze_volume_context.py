#!/usr/bin/env python3
"""Volumen como contexto en los 33 símbolos y todas las temporalidades del feed.

Solo velas cerradas. tick_volume mapeado explícitamente a la columna `volume`
de engine/_volume.py (f453bf2a...), ratio contra 20 velas previas del mismo
feed. Salida research-only: ni entrada ni veto, sin ATR y sin publicación.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import MetaTrader5 as mt5

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
for entry in (str(ROOT), str(HERE), str(ROOT / "tools" / "london")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from export_london import load_engine  # noqa: E402
from sesiones import mt5_offset  # noqa: E402
from volume_context_core import (WINDOW, activity_trend, body_range,
                                 classify_context, reaction_at_level)  # noqa: E402

OUT = ROOT / "reports" / "london_volume"
TF = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900, "M5": 300, "M1": 60}
FIELDS = ["time", "open", "high", "low", "close", "tick_volume", "real_volume"]
VOLUME_REF = ROOT / "data" / "ict2" / "engine" / "_volume.py"


def load_volume_confirm():
    spec = importlib.util.spec_from_file_location("ict2_volume_confirm", VOLUME_REF)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.volume_confirm


def closed_bars(symbol, timeframe, period, count, now_broker):
    raw = mt5.copy_rates_from_pos(symbol, timeframe, 1, count)
    if raw is None:
        raw = []
    rows = []
    for row in raw:
        opened = int(row["time"])
        if opened + period > now_broker:
            continue
        rows.append({
            "time": opened, "open": float(row["open"]), "high": float(row["high"]),
            "low": float(row["low"]), "close": float(row["close"]),
            "tick_volume": float(row["tick_volume"]),
            "real_volume": float(row["real_volume"]),
        })
    return rows


def analyze(symbol, tf_name, period, bars, volume_confirm):
    row = {"symbol": symbol, "timeframe": tf_name, "bars_loaded": len(bars),
           "source": "MT5_tick_volume", "entry_authorized": False, "veto": False}
    if len(bars) < WINDOW + 1:
        row.update(status="N/A", reason=f"INSUFFICIENT_CLOSED_BARS_{len(bars)}")
        return row
    bar = bars[-1]
    prior = bars[:-1]
    try:
        import pandas as pd
        frame = pd.DataFrame(bars)
        frame["volume"] = frame["tick_volume"]
        ratio = volume_confirm(frame, len(frame) - 1, WINDOW)
    except Exception as exc:
        ratio = None
        row["ratio_error"] = str(exc)[:120]
    trend = activity_trend(bars, WINDOW)
    reaction = reaction_at_level(bar, prior, WINDOW)
    body, rng, body_ratio = body_range(bar)
    context = classify_context(bar, ratio, trend, reaction)
    real = bar["real_volume"]
    row.update({
        "status": "OK" if ratio is not None else "N/A",
        "reason": "" if ratio is not None else "TICK_VOLUME_MEAN_ZERO",
        "bar_open_epoch": bar["time"], "bar_close_epoch": bar["time"] + period,
        "bar_close_utc": datetime.fromtimestamp(bar["time"] + period, timezone.utc)
                         .isoformat().replace("+00:00", "Z"),
        "open": bar["open"], "high": bar["high"], "low": bar["low"], "close": bar["close"],
        "body": round(body, 6), "range": round(rng, 6),
        "body_to_range": round(body_ratio, 6) if body_ratio is not None else None,
        "prior20_high": round(max(r["high"] for r in prior[-WINDOW:]), 6),
        "prior20_low": round(min(r["low"] for r in prior[-WINDOW:]), 6),
        "volume_ratio_20": round(ratio, 6) if ratio is not None else None,
        "activity_trend": trend, "reaction_at_level": reaction,
        "context_label": context["label"],
        "tick_volume_raw": bar["tick_volume"],
        "real_volume_raw": real if real > 0 and math.isfinite(real) else None,
        "real_volume_status": "AVAILABLE_UNVERIFIED" if real > 0 and math.isfinite(real)
                              else "N/A_ZERO_OR_MISSING",
    })
    return row


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    keys = []
    for row in rows:
        for key in row:
            if key not in keys:
                keys.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Volumen como contexto, 33 símbolos, 6 temporalidades")
    parser.add_argument("--repo", default=str(ROOT))
    parser.add_argument("--bars", type=int, default=80)
    args = parser.parse_args(argv)

    engine = load_engine(args.repo)
    symbols = list(engine.MT5_SYMBOLS)
    if not mt5.initialize():
        raise SystemExit(f"MT5_NO_ACCESS: {mt5.last_error()}")
    try:
        fresh = mt5.symbol_info_tick("EURUSD")
        if fresh is None:
            raise SystemExit("NO_TICK_FOR_OFFSET")
        offset = mt5_offset(int(fresh.time), datetime.now(timezone.utc))
        if offset is None:
            raise SystemExit("BROKER_OFFSET_UNAVAILABLE")
        now_broker = int(datetime.now(timezone.utc).timestamp()) + offset
        volume_confirm = load_volume_confirm()
        rows = []
        for symbol in symbols:
            for tf_name, period in TF.items():
                tf = getattr(mt5, "TIMEFRAME_" + tf_name)
                bars = closed_bars(symbol, tf, period, args.bars, now_broker)
                rows.append(analyze(symbol, tf_name, period, bars, volume_confirm))
    finally:
        mt5.shutdown()

    write_csv(OUT / "volume_context.csv", rows)
    ok = [r for r in rows if r.get("status") == "OK"]
    na = [r for r in rows if r.get("status") != "OK"]
    adds_all = [r for r in ok if r["context_label"] not in ("NEUTRAL_CONTEXT", "N/A")]
    adds = sorted(adds_all, key=lambda r: ("DECLINING" not in r["context_label"],
                                          -(float(r.get("body_to_range") or 0)),
                                          r["symbol"], r["timeframe"]))[:3]
    neutral = [r for r in ok if r["context_label"] == "NEUTRAL_CONTEXT"][:3]
    payload = {
        "schema_version": "ict3-volume-context/1.0", "source": "FundedNext MT5 tick_volume",
        "rule_ref": "data/ict2/engine/_volume.py::volume_confirm (f453bf2a...)",
        "window": WINDOW, "symbols": len(symbols), "timeframes": list(TF),
        "broker_offset_seconds": offset, "bars_requested_per_series": args.bars,
        "rows": len(rows), "ok": len(ok), "na": len(na),
        "real_volume_available": sum(1 for r in rows if r.get("real_volume_raw") is not None),
        "coverage_by_timeframe": {
            tf: {"ok": sum(1 for r in ok if r["timeframe"] == tf),
                 "na": sum(1 for r in na if r["timeframe"] == tf)} for tf in TF},
        "na_reasons": {reason: sum(1 for r in na if r.get("reason") == reason)
                       for reason in sorted({r.get("reason", "") for r in na})},
        "context_labels": {label: sum(1 for r in ok if r["context_label"] == label)
                           for label in sorted({r["context_label"] for r in ok})},
        "examples_add_context": adds[:3], "examples_no_add_context": neutral[:3],
        "limits": ["OBSERVE_ONLY_NO_ORDER", "entry_authorized=false", "no ATR", "no alerts",
                   "no deployment", "tick_volume es actividad de cotizaciones del feed, no volumen negociado",
                   "sin comparación de volúmenes brutos entre símbolos"],
    }
    (OUT / "report.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    lines = [
        "# Volumen como contexto · lista completa de símbolos", "",
        f"Fuente: `{payload['source']}`; regla `{payload['rule_ref']}`; ventana {WINDOW} velas cerradas previas del mismo feed.",
        f"Cobertura: {len(symbols)} símbolos × {len(TF)} temporalidades = {len(rows)} series; OK {len(ok)}, N/A {len(na)}.",
        f"Offset broker actual: {offset}s; barras solicitadas por serie: {args.bars}; se descartó la vela abierta.",
        f"real_volume disponible y verificado: {payload['real_volume_available']} series; resto N/A.", "",
        "tick_volume mide actividad de cotizaciones de este feed. No es volumen negociado, ni compras/ventas,",
        "y el color de la barra no prueba quién dominó. Los ratios son relativos por símbolo/temporalidad;",
        "no se comparan volúmenes brutos entre símbolos. Es un filtro de contexto, no una entrada ni un veto.", "",
        "## Cobertura por temporalidad", "", "| TF | OK | N/A |", "|---|---:|---:|",
    ]
    for tf in TF:
        c = payload["coverage_by_timeframe"][tf]
        lines.append(f"| {tf} | {c['ok']} | {c['na']} |")
    lines += ["", "## Etiquetas de contexto", ""]
    for label, n in payload["context_labels"].items():
        lines.append(f"- `{label}`: {n}")
    for title, group in (("Aporta contexto", adds), ("No aporta contexto", neutral)):
        lines += ["", f"## Ejemplos que {title.lower()}", ""]
        for r in group or [{"symbol": "NONE", "timeframe": "-", "reason": "SIN_MUESTRA"}]:
            lines.append(f"- {r['symbol']} {r['timeframe']}: ratio={r.get('volume_ratio_20')}, "
                         f"trend={r.get('activity_trend')}, label={r.get('context_label', r.get('reason'))}, "
                         f"reaction={r.get('reaction_at_level')}, body/range={r.get('body_to_range')}.")
    lines += ["", "Sin ATR, órdenes, alertas ni despliegue. Sin publicación."]
    (OUT / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"rows": len(rows), "ok": len(ok), "na": len(na),
                      "pdf": str(OUT / "REPORT.md")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
