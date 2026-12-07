#!/usr/bin/env python3
"""EUR/CAD NY opening-box V4, offline research only; no orders or app integration."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import statistics
import sys
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from ny_box_v4_core import (Bar, COST_PIPS, M5, M15, PIP, diff_ci, index_bars,
                            study_session, wilson)

UTC = timezone.utc
NY_TZ = ZoneInfo("America/New_York")
EU_TZ = ZoneInfo("Europe/Helsinki")
SERVER = "FundedNext-Server 3"
FIELDS = ("time", "open", "high", "low", "close", "tick_volume", "spread", "real_volume")
LABELS = ("BREAK", "REJECTION", "LATERAL")
TRACKS = ("verified", "fixed_plus2", "seasonal_plus2_plus3")


def iso(epoch):
    return datetime.fromtimestamp(epoch, UTC).isoformat()


def ny_open(day):
    return datetime.combine(day, time(8), NY_TZ)


def clock(day, track, dated):
    if track == "verified":
        return dated.get(str(day))
    if track == "fixed_plus2":
        return 7200
    return int(ny_open(day).astimezone(EU_TZ).utcoffset().total_seconds())


def clock_evidence():
    out = {}
    for f in (ROOT / "reports/ict3_london/snapshots").glob(
            "????-??-??/london_0815/freshness_report.json"):
        offset = json.loads(f.read_text(encoding="utf-8")).get("broker_clock_offset_seconds")
        if offset in (0, 7200, 10800):
            out[f.parent.parent.name] = {"seconds": offset,
                                         "source": f.relative_to(ROOT).as_posix(),
                                         "sha256": digest(f.read_bytes())}
    return out


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def support(start, end):
    return (datetime.combine(start - timedelta(days=3), time(), UTC),
            datetime.combine(end + timedelta(days=1), time(), UTC) - timedelta(seconds=1))


def read_terminal(start, end):
    import MetaTrader5 as mt5
    clock_check_start = datetime.now(UTC)
    if not mt5.initialize():
        raise RuntimeError(f"MT5 history unavailable: {mt5.last_error()}")
    try:
        terminal, account = mt5.terminal_info(), mt5.account_info()
        if terminal is None or account is None or account.server != SERVER:
            raise RuntimeError("connected terminal is not the expected broker server")
        probe = mt5.symbol_info_tick("EURUSD")
        now = datetime.now(UTC)
        if probe is None:
            raise RuntimeError("could not validate live broker-encoding offset")
        diff = int(probe.time) - now.timestamp()
        off = round(diff / 3600) * 3600
        if off not in (0, 7200, 10800) or not -120 <= diff - off <= 5:
            raise RuntimeError("clock probe was stale or broker offset was inconsistent")
        born, until = support(start, end)
        sources = {}
        for key, tf in (("M5", mt5.TIMEFRAME_M5), ("M15", mt5.TIMEFRAME_M15)):
            raw = mt5.copy_rates_range("EURCAD", tf, born, until)
            if raw is None or not len(raw):
                raise RuntimeError(f"MT5 history did not return {key}: {mt5.last_error()}")
            if any(column not in raw.dtype.names for column in FIELDS):
                raise RuntimeError(f"unexpected {key} MT5 rates schema")
            sources[key] = [tuple(row[x].item() for x in FIELDS) for row in raw]
    finally:
        mt5.shutdown()
    return sources, {
        "server": SERVER, "symbol": "EURCAD", "probe_symbol": "EURUSD",
        "clock_probe_started_utc": clock_check_start.isoformat(),
        "retrieved_asof_utc": now.isoformat(), "snapshot_live_offset": off,
        "probe_broker_epoch": int(probe.time),
        "broker_cutoff": int(now.timestamp()) + int(off),
        "query_bounds_encoded_as_utc": [born.isoformat(), until.isoformat()],
        "dated_offset_evidence": clock_evidence(),
    }


def canonical(rows):
    f = io.StringIO(newline="")
    w = csv.writer(f, lineterminator="\n")
    w.writerow(FIELDS)
    w.writerows(rows)
    return f.getvalue().encode("ascii")


def export_inputs(out, raw, metadata):
    manifest = dict(metadata, schema="ny_box_v4_exact_inputs/1", files={})
    for tf, rows in raw.items():
        data = canonical(rows)
        zipped = gzip.compress(data, compresslevel=6, mtime=0)
        filename = f"eurcad_{tf.lower()}_raw.csv.gz"
        (out / filename).write_bytes(zipped)
        manifest["files"][tf] = {
            "filename": filename, "sha256_exact_csv": digest(data),
            "sha256_gzip": digest(zipped), "rows": len(rows),
            "first_open_broker": min(row[0] for row in rows),
            "last_open_broker": max(row[0] for row in rows),
        }
    write_json(out / "inputs.json", manifest)
    return manifest


def import_inputs(path):
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if (manifest.get("schema"), manifest.get("symbol")) != ("ny_box_v4_exact_inputs/1", "EURCAD"):
        raise ValueError("wrong archive schema or symbol")
    sources = {}
    for tf in ("M5", "M15"):
        info = manifest["files"][tf]
        stem = f"eurcad_{tf.lower()}_raw.csv.gz"
        if info["filename"] != stem:
            raise ValueError(f"{tf} filename does not match archive contract")
        zipped = (path.parent / stem).read_bytes()
        if digest(zipped) != info["sha256_gzip"]:
            raise ValueError(f"{tf} compressed input hash mismatch")
        data = gzip.decompress(zipped)
        if digest(data) != info["sha256_exact_csv"]:
            raise ValueError(f"{tf} exact input hash mismatch")
        reader = csv.reader(io.StringIO(data.decode("ascii"), newline=""))
        if tuple(next(reader)) != FIELDS:
            raise ValueError(f"{tf} input schema mismatch")
        rows = [(int(t), float(o), float(h), float(l), float(c), int(v), int(s), int(r))
                for t, o, h, l, c, v, s, r in reader]
        if len(rows) != info["rows"]:
            raise ValueError(f"{tf} row count mismatch")
        sources[tf] = rows
    return sources, manifest


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False,
                               allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def materialize(raw, broker_now):
    series, quality = {}, {}
    for name, p in (("M5", M5), ("M15", M15)):
        rows = raw[name]
        closed = [Bar(*r[:6]) for r in rows if r[0] + p <= broker_now]
        series[name], dup, bad = index_bars(closed, p)
        times = sorted(series[name])
        quality[name] = dict(
            mt5_api_rows=len(rows), analyzed_closed_valid=len(times),
            forming_or_future_omitted=len(rows) - len(closed), duplicate_opens=dup,
            invalid_ohlc_or_grid_rows=bad,
            gap_intervals=sum(y-x != p for x,y in zip(times, times[1:])),
            first_open_broker=times[0] if times else None,
            last_open_broker=times[-1] if times else None,
        )
    return series, quality


def stat(rows, key):
    q = Counter(r.get(key) for r in rows)
    counts = {k:q[k] for k in LABELS}
    n = sum(counts.values())
    hits = counts["REJECTION"] + counts["LATERAL"]
    return dict(total=len(rows), n=n, counts=counts, no_break=hits,
                p=hits/n if n else None, ci95=wilson(hits,n),
                censored={k:v for k,v in q.items() if k not in LABELS})


def cmp(a, b):
    return diff_ci(a["no_break"],a["n"],b["no_break"],b["n"])


def paper(rows):
    entries = sum(bool(r.get("paper_entered")) for r in rows)
    realized = [r for r in rows if r.get("paper_gross_r") is not None]
    n = len(realized)
    pnl = [r["paper_gross_r"] for r in realized]
    month_pnl = {}
    for r in realized:
        month_pnl.setdefault(r["date"][:7], []).append(r["paper_gross_r"])
    return dict(
        opportunities_at_l=len(rows), entries=entries, realized=n, censored_entries=entries-n,
        status=dict(Counter(r.get("paper_status") for r in rows)),
        gross_mean_r=statistics.mean(pnl) if n else None,
        gross_total_r=sum(pnl) if n else None,
        gross_positive=sum(v>0 for v in pnl),
        positive_months=sum(sum(a)>0 for a in month_pnl.values()), months=len(month_pnl),
        sensitivity_mean_r={
            str(fee): statistics.mean(r["paper_gross_r"] - fee*PIP/r["paper_risk"] for r in realized)
            if n else None for fee in COST_PIPS},
    )


def summarize(rows, exclusions):
    decision = [r for r in rows if r["decision_available"]]
    yes = [r for r in decision if r["gate"] == "FIRE"]
    no = [r for r in decision if r["gate"] == "NO_FIRE"]
    vol_yes = [r for r in yes if r["volume_over_one"] is True]
    vol_no = [r for r in yes if r["volume_over_one"] is False]
    gate = {k:stat(v,"outcome_l") for k,v in {"fire":yes,"no_fire":no}.items()}
    vol = {k:stat(v,"outcome_l") for k,v in {"gt_one":vol_yes,"lte_one":vol_no}.items()}
    return dict(
        first_rejection_candidates=len(rows), exclusions=exclusions,
        exclusion_counts=dict(Counter(x["reason"] for x in exclusions)),
        standalone_a=stat(rows,"outcome_a"), baseline_l=stat(decision,"outcome_l"),
        decision_states=dict(Counter(r["gate"] for r in rows)),
        volume_unavailable_in_m5_fire=len(yes)-len(vol_yes)-len(vol_no),
        effort_counts={str(k):v for k,v in Counter(r["effort_divergence"] for r in decision).items()},
        m5=gate, m5_lift=cmp(gate["fire"],gate["no_fire"]),
        volume=vol, volume_lift=cmp(vol["gt_one"],vol["lte_one"]),
        paper={k:paper(v) for k,v in {"baseline":decision,"m5_fire":yes,"m5_no_fire":no,
                                     "m5_volume_gt_one":vol_yes,"m5_volume_lte_one":vol_no}.items()},
    )


def replay(start, end, sources, metadata):
    broker_now = metadata["broker_cutoff"]
    dated = {day:v["seconds"] for day,v in metadata["dated_offset_evidence"].items()}
    s, q = materialize(sources, broker_now)
    outcomes, samples = {}, []
    for track in TRACKS:
        rows, exclusions = [], []
        for i in range((end-start).days+1):
            day = start + timedelta(days=i)
            if day.weekday() >= 5:
                continue
            offset = clock(day, track, dated)
            if offset is None:
                exclusions.append(dict(date=str(day),reason="UNVERIFIED_BROKER_OFFSET"))
                continue
            row, why = study_session(s["M15"],s["M5"],int(ny_open(day).timestamp())+offset,broker_now)
            if row is None:
                exclusions.append(dict(date=str(day),reason=why))
                continue
            for k in ("a","l","fired_at","session_end"):
                epoch = row.get(k+"_broker")
                row[k+"_utc"] = iso(epoch-offset) if epoch is not None else None
            rows.append(dict(track=track,date=str(day),offset_seconds=offset,**row))
        summary = summarize(rows,exclusions)
        summary["year_sample"] = {
            y: {k: v for k,v in summarize([r for r in rows if r["date"][:4] == y],[]).items()
                if k in ("baseline_l","m5","m5_lift","volume","volume_lift","paper")}
            for y in sorted(set(r["date"][:4] for r in rows))}
        outcomes[track] = summary
        samples.extend(rows)
    return dict(schema="ny_box_v4/1", symbol="EURCAD", mode="OBSERVE_ONLY_NO_ORDER",
                entry_authorized=False, input_data_quality=q, tracks=outcomes,
                request={"start":str(start),"end":str(end)},
                spans="Retrospective only. Switches never selected by performance.",
                inputs_sha256={k:x["sha256_exact_csv"] for k,x in metadata["files"].items()},
                dated_offset_evidence=metadata["dated_offset_evidence"]), samples


def fmt(x, digits=2):
    return "N/D" if x is None else f"{x:.{digits}f}"


def pct(x):
    return "N/D" if x is None else f"{100*x:.1f}%"


def group(q):
    return f'{q["no_break"]}/{q["n"]} ({pct(q["p"])})'


def ci(q):
    lo,hi = q["ci95"]
    return "N/D" if lo is None else f"{100*q['lift']:+.1f} pp [{100*lo:+.1f}, {100*hi:+.1f}]"


def render(report):
    lines = [
        "# EUR/CAD: simulación causal de la caja de Nueva York, v4",
        "", "Solo investigación: OBSERVE_ONLY_NO_ORDER. Sin entradas, alertas ni despliegue.",
        "", f"Fechas solicitadas: {report['request']['start']} a {report['request']['end']}.",
        "M15 y M5 son velas de precio Bid aproximado del bróker; no son datos de ejecución Ask.",
        "El archivo inputs.json fija SHA-256 de todos los campos devueltos por MT5 y separa las velas cerradas.",
        "La pista verificada solo usa offset con evidencia fechada previa; las demás son hipótesis de reloj, no replicaciones. Sin holdout prospectivo.",
        "", "## Reglas fijas",
        "Caja: vela 08:00–08:15 Nueva York. Primera mecha que llega al techo con apertura estrictamente inferior; debe cerrar estrictamente por debajo. A es ese cierre. Si hay un hueco antes, el primer toque es desconocido.",
        "L = A + 15 min. M5 usa cierres A+5, A+10 y L; referencia: último pivote de mínimo adyacente conocido desde la apertura de cada M5, con dos velas derechas cerradas y OHLC consecutivo. La etiqueta mide cuatro cierres M15: L+15, +30, +45, +60, o censura por hueco/fin de sesión. Ruptura = dos cierres consecutivos por encima del techo; si no, rechazo = algún cierre en o bajo el punto medio; resto lateral.",
        "A sin filtro se cuenta aparte con cierres A+15…A+60, no comparte la etiqueta de L.",
        "Volumen relativo = tick_volume de rechazo / media de 20 M15 previas contiguas. No es volumen global. >1 vs ≤1 solo dentro de M5 disparado, no contra su grupo padre. Esfuerzo usa 20 M5 ya cerradas a L, sin usarlo como disparador.",
        "", "| Reloj | M5 disparado, sin ruptura | M5 no disparado, sin ruptura | Diferencia [IC95] | Vol >1 | Vol ≤1 | Dif. volumen [IC95] |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for key,r in report["tracks"].items():
        lines.append(f"| {key} | {group(r['m5']['fire'])} | {group(r['m5']['no_fire'])} | {ci(r['m5_lift'])} | {group(r['volume']['gt_one'])} | {group(r['volume']['lte_one'])} | {ci(r['volume_lift'])} |")
    lines += ["", "IC Wilson-Newcombe nominales para grupos disjuntos, no corregidos por dependencia temporal. N/D no es cero. Cohortes exploratorias parcialmente superpuestas, no agrupar.",
        "", "## Paper, simulación separada",
        "Selección por primer rechazo conocido en A y reglas conocidas a L; no selecciona con la etiqueta futura. Acceso al open exacto M5 de L como aproximación Bid. Stop a un tick sobre la caja; veto si una M5 entre A y L ya lo alcanzó o si faltan datos/geometría válida. La mecha de la propia señal (antes de A) no es causalmente un veto retrospectivo.",
        "Objetivo 2R; stop primero en vela ambigua; si abre más allá del stop, salida adversa al open. Salida en close de L+60 si no se resolvió antes. No se rellena un hueco de datos ni se cruza medianoche del bróker. Beneficio en R del riesgo inicial. Costes supuestos resta fija en pips, no spread/slippage realizado ni regla Ask. No hay resultado neto verificable.",
        "", "| Reloj | Estrategia | Oportunidades | Entradas | Resueltas | Bruto R medio | 0,5 pip | 1 pip | 2 pips |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for key,r in report["tracks"].items():
        for name,v in r["paper"].items():
            lines.append(f"| {key} | {name} | {v['opportunities_at_l']} | {v['entries']} | {v['realized']} | {fmt(v['gross_mean_r'],3)} | {fmt(v['sensitivity_mean_r']['0.5'],3)} | {fmt(v['sensitivity_mean_r']['1.0'],3)} | {fmt(v['sensitivity_mean_r']['2.0'],3)} |")
    lines += ["", "Detalle: report.json y sessions.csv contienen cuentas, IC, exclusiones, censura, bloques por año y tiempos exactos. No usar para operar."]
    return "\n".join(lines)+"\n"


def main(argv=None):
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--start", default="2024-01-01", type=date.fromisoformat)
    cmd.add_argument("--end", default="2026-11-24", type=date.fromisoformat)
    cmd.add_argument("--out", type=Path, default=ROOT/"reports/ny_box_v4")
    cmd.add_argument("--inputs",type=Path,help="rehash and replay previous inputs.json without MT5")
    args = cmd.parse_args(argv)
    if args.end < args.start:
        cmd.error("end must not precede start")
    if args.out.exists():
        cmd.error("output already exists; use a new path instead of overwriting evidence")
    if args.inputs:
        raw, meta = import_inputs(args.inputs)
        requested = support(args.start,args.end)
        bounds = [datetime.fromisoformat(x) for x in meta["query_bounds_encoded_as_utc"]]
        if requested[0] < bounds[0] or requested[1] > bounds[1]:
            cmd.error("requested dates not covered by original archive query")
    else:
        raw, meta = read_terminal(args.start,args.end)
    args.out.mkdir(parents=True)
    if args.inputs:
        write_json(args.out/"input_reference.json",meta)
    else:
        meta = export_inputs(args.out,raw,meta)
    report, rows = replay(args.start,args.end,raw,meta)
    write_json(args.out/"report.json",report)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with (args.out/"sessions.csv").open("w",encoding="utf-8",newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    (args.out/"REPORT.md").write_text(render(report),encoding="utf-8",newline="\n")
    print(render(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
