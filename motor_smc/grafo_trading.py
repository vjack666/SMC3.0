"""Read-only bridge from the trading knowledge graph to the ICT3 server."""
import json
from pathlib import Path

from ict3_rules import STAGES, VERSION, decision_trace

ROOT = Path(__file__).resolve().parents[1]
GRAPH_PATH = ROOT / "graphify-out" / "graph.json"
MEMORY_PATH = ROOT / "GRAFO_TRADING.md"
STAGE_LABELS = {
    "direction": "dirección y nivel diario PDH/PDL",
    "break": "aceptación de ruptura al cierre M15",
    "poi": "POI causal principal (FVG/OB)",
    "retest": "retorno al POI después de confirmarlo",
    "m5_data": "datos M5/M1 disponibles al mismo corte",
    "defense": "defensa confirmada en M5",
    "structure": "ruptura de estructura M5 en la dirección del sesgo",
    "stop": "stop estructural válido y unidad de riesgo definida",
    "targets": "TP1 >= 3R y TP2 >= 5R en niveles distintos",
}


def _graphify_status():
    if not GRAPH_PATH.is_file():
        return {"status": "UNAVAILABLE", "nodes": 0, "links": 0,
                "built_at_commit": None, "freshness": "UNKNOWN"}
    try:
        graph = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
        source_paths = [*ROOT.glob("*.py"), *ROOT.glob("motor_smc/*.py"),
                        ROOT / "GRAFO_TRADING.md", ROOT / "app.js"]
        source_paths = [p for p in source_paths if p.is_file()]
        newest = max((p.stat().st_mtime for p in source_paths), default=0)
        freshness = "CURRENT" if GRAPH_PATH.stat().st_mtime >= newest else "STALE"
        return {"status": "AVAILABLE", "nodes": len(graph.get("nodes", [])),
                "links": len(graph.get("links", [])),
                "built_at_commit": graph.get("built_at_commit"),
                "freshness": freshness}
    except (OSError, ValueError, TypeError):
        return {"status": "UNREADABLE", "nodes": 0, "links": 0,
                "built_at_commit": None, "freshness": "UNKNOWN"}


def _memory_summary(limit=8):
    if not MEMORY_PATH.is_file():
        return []
    try:
        lines = MEMORY_PATH.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    sections = []
    heading, excerpt = None, []
    for line in lines + ["## END"]:
        if line.startswith("## "):
            if heading:
                sections.append({"title": heading, "summary": " ".join(excerpt)[:320]})
                if len(sections) >= limit:
                    break
            heading, excerpt = line[3:].strip(), []
        elif heading and line.strip() and not line.startswith(("|", "```", "#")) and len(excerpt) < 2:
            excerpt.append(line.strip())
    return sections


def describe():
    """Return a compact, UI-safe description of the active graph rule and map."""
    return {
        "status": "ACTIVE" if MEMORY_PATH.is_file() else "RULE_ACTIVE_MEMORY_MISSING",
        "function": "calificar continuación ICT3 y devolver el primer requisito pendiente",
        "rule": VERSION,
        "runtime": "ict3_rules.decision_trace",
        "memory": "GRAFO_TRADING.md",
        "stages": [{"id": stage, "label": STAGE_LABELS[stage]} for stage in STAGES],
        "mode": "OBSERVE_ONLY_NO_ORDER",
        "entry_authorized": False,
        "graphify": _graphify_status(),
        "memory_sections": _memory_summary(),
        "limits": ["El grafo conserva relaciones, reglas y casos; no inventa datos de mercado.",
                   "Las decisiones se calculan con evidencia ICT3 al corte y no envían órdenes."],
    }


def trace(event, *, lower_ready=False):
    """Use the canonical executable rule while making its read-only contract explicit."""
    result = decision_trace(event, lower_ready=lower_ready)
    return result | {"mode": "OBSERVE_ONLY_NO_ORDER", "entry_authorized": False}
