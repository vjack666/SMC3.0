"""Read-only contract for active M15 ICT observations and historical payloads.

The active payload is produced by ``ict.ict3_payload`` from closed D1/H4/H1/M15
bars. M5/M1 confirmation fields remain documented and validated only for
historical compatibility.
"""
from dataclasses import dataclass
from typing import Any

CONTRACT_VERSION = "1.0"
SCHEMA_VERSION = "0.2-research"
MODE = "OBSERVE_ONLY_NO_ORDER"
AUTHORITY_TIMEFRAMES = ("D1", "H4", "H1", "M15")
OPTIONAL_TOP_LEVEL = frozenset({"authority_timeframes"})

# Claves que nunca pueden aparecer en un bloque observacional.
FORBIDDEN_KEYS = frozenset({
    "entry", "order", "fill", "lots", "volume", "pnl", "position",
    "cash_value", "balance", "equity", "margin", "ticket", "deal",
})

NUMBER = (int, float)


@dataclass(frozen=True)
class Field:
    """Un campo del contrato: tipo, nulabilidad, unidad, procedencia y sentido."""

    kind: Any
    nullable: bool
    unit: str
    source: str
    meaning: str

    def describe(self):
        kind = self.kind
        name = getattr(kind, "__name__", None)
        if name is None:
            name = "|".join(getattr(item, "__name__", str(item)) for item in kind)
        return {"type": name, "nullable": self.nullable, "unit": self.unit,
                "source": self.source, "meaning": self.meaning}


# --------------------------------------------------------------------------- #
# Diccionario de campos                                                        #
# --------------------------------------------------------------------------- #
TOP_LEVEL: dict[str, Field] = {
    "schema_version": Field(str, False, "-", "interno",
                            "Version del bloque ict3; hoy 0.2-research."),
    "mode": Field(str, False, "-", "interno", "Siempre OBSERVE_ONLY_NO_ORDER."),
    "events": Field(list, False, "-", "daily_break_studies + link_breaks",
                    "Expedientes causales, uno por ruptura aceptada."),
    "load": Field(dict, False, "-", "perfil ICT",
                  "Metadatos heredados; el flujo activo no solicita M5/M1."),
    "authority_timeframes": Field(list, False, "-", "perfil ICT activo",
                                  "Marcos de velas cerradas requeridos por el flujo activo."),
}

EVENT: dict[str, Field] = {
    "event_id": Field(str, False, "-", "daily_break_studies",
                      "Identificador determinista de la ruptura."),
    "symbol": Field(str, False, "-", "consulta /api/ict", "Activo consultado."),
    "session_open": Field(int, False, "epoch s", "D1", "Apertura de la sesion diaria."),
    "observed_at": Field(int, False, "epoch s", "M15 cerrada", "Instante en que se conocio el evento."),
    "state_time": Field(int, False, "epoch s", "maquina de estados", "Instante del ultimo estado."),
    "accept_time": Field(int, True, "epoch s", "M15 cerrada", "Cierre que acepto la ruptura."),
    "level_name": Field(str, False, "-", "D1", "PDH o PDL."),
    "level": Field(NUMBER, False, "precio", "D1", "Nivel de liquidez leido."),
    "direction": Field(int, False, "+1/-1", "D1 + M15", "Sentido de la ruptura."),
    "force": Field(dict, False, "-", "cuerpo/rango M15", "Medidas de la vela de senal."),
    "link_state": Field(str, False, "-", "link_breaks", "Resultado de la asociacion causal."),
    "current_state": Field(str, False, "-", "maquina de estados", "Estado causal actual."),
    "retest_at": Field(int, True, "epoch s", "M15 cerrada", "Cierre del retest observado."),
    "poi_candidates": Field(list, False, "-", "FVG/OB ICT 2.0", "Zonas canonicas candidatas."),
    "primary_poi": Field((dict, str), True, "-", "link_breaks",
                         "Zona principal asociada (objeto) o id heredado de zona."),
    "transition_history": Field(list, False, "-", "maquina de estados", "Transiciones con hora y motivo."),
    "window_results": Field(dict, False, "-", "link_breaks", "Resultado por ventana de observacion."),
    "observation_windows": Field(list, False, "-", "link_breaks", "Ventanas comparables usadas."),
    "pending_evidence": Field(list, False, "-", "motor", "Evidencia que todavia falta; nunca se inventa."),
    "wait_reason": Field(str, False, "-", "motor", "Union de pending_evidence o OBSERVATION_ONLY."),
    "entry_authorized": Field(bool, False, "-", "politica", "Siempre false."),
    "mode": Field(str, False, "-", "politica", "Siempre OBSERVE_ONLY_NO_ORDER."),
    "confirmation_state": Field(str, False, "-", "evidencia historica",
                                "Campo heredado M5/M1; no se genera en el flujo activo."),
    "defense_at": Field(int, True, "epoch s", "evidencia historica",
                        "Campo heredado de defensa M5; no se genera en el flujo activo."),
    "m5_structure_kind": Field(str, True, "BOS/CHOCH/MSS", "evidencia historica",
                               "Campo heredado M5; no se genera en el flujo activo."),
    "m5_structure_at": Field(int, True, "epoch s", "evidencia historica",
                             "Campo heredado M5; no se genera en el flujo activo."),
    "m1_structure_kind": Field(str, True, "BOS/CHOCH/MSS", "evidencia historica",
                               "Campo heredado M1; no se genera en el flujo activo."),
    "m1_structure_at": Field(int, True, "epoch s", "evidencia historica",
                             "Campo heredado M1; no se genera en el flujo activo."),
    "stop_basis": Field(str, False, "-", "evidencia historica",
                        "Campo heredado; la autoridad M15 activa no define stops."),
    "stop_price": Field(NUMBER, True, "precio", "evidencia historica",
                        "Campo heredado; no es una entrada ni se genera activamente."),
    "stop_observed_at": Field(int, True, "epoch s", "evidencia historica",
                              "Campo heredado; no se genera en el flujo activo."),
    "target_policy_status": Field(str, False, "-", "evidencia historica",
                                  "Campo heredado; la autoridad M15 activa no define objetivos."),
    "target_price": Field(NUMBER, True, "precio", "evidencia historica",
                          "Campo heredado; no se genera en el flujo activo."),
    "decision_trace": Field(dict, False, "-", "ICT3-CONT-v1", "Primera condicion pendiente, lado y etapas satisfechas."),
    "target_price_2": Field(NUMBER, True, "precio", "liquidez conocida", "Segunda estructura distinta."),
    "target_r_1": Field(NUMBER, True, "R", "liquidez conocida", "Distancia del primer objetivo / riesgo."),
    "target_r_2": Field(NUMBER, True, "R", "liquidez conocida", "Distancia del segundo objetivo / riesgo."),
    "target_liquidity": Field(list, False, "-", "evidencia historica",
                              "Campo heredado M5/M1; no se genera en el flujo activo."),
}

LOAD: dict[str, Field] = {
    "m5_loaded": Field(bool, False, "-", "compatibilidad",
                       "Siempre false en la salida activa; M5 no se solicita."),
    "m1_loaded": Field(bool, False, "-", "compatibilidad",
                       "Siempre false en la salida activa; M1 no se solicita."),
    "last_closed_m5": Field(int, True, "epoch s", "evidencia historica",
                            "Ultimo cierre heredado; null en la salida activa."),
    "last_closed_m1": Field(int, True, "epoch s", "evidencia historica",
                            "Ultimo cierre heredado; null en la salida activa."),
    "coverage": Field(dict, False, "-", "compatibilidad",
                      "Cobertura M5/M1 heredada; ceros en la salida activa."),
    "load_reason": Field(str, False, "-", "perfil ICT",
                         "NOT_USED_M15_AUTHORITY en la salida activa."),
}

COVERAGE: dict[str, Field] = {
    "m5_bars_closed": Field(int, False, "velas", "compatibilidad", "Conteo historico; cero en el flujo activo."),
    "m1_bars_closed": Field(int, False, "velas", "compatibilidad", "Conteo historico; cero en el flujo activo."),
    "m5_first_closed": Field(int, True, "epoch s", "evidencia historica", "Cierre M5 mas antiguo; null en el flujo activo."),
    "m1_first_closed": Field(int, True, "epoch s", "evidencia historica", "Cierre M1 mas antiguo; null en el flujo activo."),
    "events_requested": Field(int, False, "eventos", "compatibilidad", "Solicitudes historicas; cero en el flujo activo."),
}

TRANSITION: dict[str, Field] = {
    "from": Field(str, False, "-", "maquina de estados", "Estado anterior."),
    "to": Field(str, False, "-", "maquina de estados", "Estado nuevo."),
    "at": Field(int, False, "epoch s", "vela cerrada", "Instante de la transicion."),
    "reason": Field(str, False, "-", "motor", "Motivo legible de la transicion."),
}

LIQUIDITY: dict[str, Field] = {
    "kind": Field(str, False, "BROKEN_LEVEL/M5_SWING/M1_SWING", "evidencia historica",
                  "Tipo de liquidez conservada de payloads anteriores."),
    "price": Field(NUMBER, False, "precio", "evidencia historica",
                   "Precio de liquidez conservada de payloads anteriores."),
    "observed_at": Field(int, False, "epoch s", "evidencia historica",
                         "Instante de liquidez conservado de payloads anteriores."),
}

CATALOG = {
    "contract_version": CONTRACT_VERSION,
    "schema_version": SCHEMA_VERSION,
    "mode": MODE,
    "sections": {
        "ict3": TOP_LEVEL, "event": EVENT, "load": LOAD,
        "coverage": COVERAGE, "transition": TRANSITION, "liquidity": LIQUIDITY,
    },
}

# Campos históricos que pueden aparecer completos en payloads generados por
# ict3_confirm. El productor activo M15 no los emite.
CONFIRMATION_FIELDS = frozenset({
    "confirmation_state", "defense_at", "m5_structure_kind", "m5_structure_at",
    "m1_structure_kind", "m1_structure_at", "stop_basis", "stop_price",
    "stop_observed_at", "target_policy_status", "target_price", "target_liquidity",
})
ACTIVE_FLOW_DISALLOWED_FIELDS = CONFIRMATION_FIELDS | frozenset({
    "decision_trace", "target_price_2", "target_r_1", "target_r_2",
    "expiry", "expiry_at", "expiry_utc", "expires_at",
})


_ADDITIVE_EVENT_FIELDS = frozenset({"decision_trace", "target_price_2", "target_r_1", "target_r_2"})


def _event_fields(event):
    if isinstance(event, dict) and CONFIRMATION_FIELDS.intersection(event):
        return {key: field for key, field in EVENT.items()
                if key not in _ADDITIVE_EVENT_FIELDS or key in event}
    return {key: field for key, field in EVENT.items()
            if key not in CONFIRMATION_FIELDS
            and (key not in _ADDITIVE_EVENT_FIELDS or isinstance(event, dict) and key in event)}

# Campos del contrato anterior que se conservan sin cambio para clientes actuales.
LEGACY_BREAK_FIELDS = (
    "event_id", "session_open", "source_open", "level_name", "level", "direction",
    "signal_open", "signal_close", "body_ratio", "body_multiple", "close_extension",
    "close_location", "strong_body", "strong_range", "strong_extension", "strong",
    "state", "observed_at", "state_time", "accept_time", "accept_open", "failure_time",
)

# Casos de espera que un consumidor debe poder distinguir.
WAIT_CASES = {
    "M15_RETEST_OBSERVED": {
        "description": "Retest observado con velas M15 cerradas; no se solicitan marcos inferiores.",
        "wait_reason": "OBSERVATION_ONLY",
        "load_reason": "NOT_USED_M15_AUTHORITY",
    },
    "OBSERVATION_ONLY": {
        "description": "Lectura activa de solo observación, sin carga de M5/M1.",
        "wait_reason": "OBSERVATION_ONLY",
        "load_reason": "NOT_USED_M15_AUTHORITY",
    },
    "SIN_RETEST": {
        "description": "Ruptura aceptada todavia sin retest observable.",
        "wait_reason": "RETEST_NOT_OBSERVED",
        "load_reason": ("NOT_USED_M15_AUTHORITY", "NOT_REQUESTED_NO_M15_RETEST"),
    },
    "DATOS_AUSENTES": {
        "description": "Caso histórico: no hay velas M5/M1 cerradas utilizables al corte.",
        "wait_reason": "M5_M1_CONFIRMATION_NOT_LOADED",
        "load_reason": ("LOWER_SOURCE_UNAVAILABLE", "LOWER_SOURCE_MALFORMED",
                        "NO_CLOSED_M5_BARS_AT_CUTOFF", "M1_BARS_UNAVAILABLE_M5_USED"),
    },
    "EVIDENCIA_INSUFICIENTE": {
        "description": "Caso histórico: datos cargados, pero falta defensa, estructura, stop o liquidez.",
        "wait_reason": "M5_M1_CONFIRMATION_NOT_COMPLETE",
        "load_reason": "M5_M1_LOADED",
    },
}


def describe():
    """Devuelve el catalogo en tipos JSON (util para documentacion y pruebas)."""
    return {
        "contract_version": CONTRACT_VERSION,
        "schema_version": SCHEMA_VERSION,
        "mode": MODE,
        "authority_timeframes": list(AUTHORITY_TIMEFRAMES),
        "forbidden_keys": sorted(FORBIDDEN_KEYS),
        "legacy_break_fields": list(LEGACY_BREAK_FIELDS),
        "confirmation_fields": sorted(CONFIRMATION_FIELDS),
        "wait_cases": WAIT_CASES,
        "sections": {
            name: {key: field.describe() for key, field in fields.items()}
            for name, fields in CATALOG["sections"].items()
        },
    }


def _type_ok(value, field):
    if value is None:
        return field.nullable
    if field.kind is bool:
        return isinstance(value, bool)
    if field.kind is NUMBER:
        return isinstance(value, NUMBER) and not isinstance(value, bool)
    if isinstance(field.kind, tuple):
        return isinstance(value, field.kind) and not isinstance(value, bool)
    return isinstance(value, field.kind) and not isinstance(value, bool)


def _check_section(node, fields, label, issues, *, optional=()):
    if not isinstance(node, dict):
        issues.append(f"{label}: esperado objeto, get {type(node).__name__}")
        return
    for key, field in fields.items():
        if key not in node:
            if key not in optional:
                issues.append(f"{label}.{key}: campo ausente")
            continue
        if not _type_ok(node[key], field):
            issues.append(f"{label}.{key}: tipo o nulabilidad invalida")
    for key in node:
        if key in FORBIDDEN_KEYS:
            issues.append(f"{label}.{key}: clave prohibida")


def _check_time(value, label, cutoff, issues):
    if value is not None and cutoff is not None:
        if not isinstance(value, int) or isinstance(value, bool) or value > cutoff:
            issues.append(f"{label}: instante posterior al corte")


def validate(block, *, cutoff=None):
    """Comprueba un bloque ``ict3`` completo y devuelve lista de incidencias.

    The active producer uses closed M15 authority and no lower timeframe load.
    ``cutoff`` uses the broker time basis or the explicit replay cutoff.
    """
    issues = []
    if not isinstance(block, dict):
        return ["ict3: esperado objeto, get " + type(block).__name__]
    _check_section(block, TOP_LEVEL, "ict3", issues, optional=OPTIONAL_TOP_LEVEL)
    if "authority_timeframes" in block and block["authority_timeframes"] != list(AUTHORITY_TIMEFRAMES):
        issues.append("ict3.authority_timeframes: perfil de autoridad inesperado")
    if block.get("schema_version") not in (None, SCHEMA_VERSION):
        issues.append("ict3.schema_version: version desconocida")
    if block.get("mode") not in (None, MODE):
        issues.append("ict3.mode: politica inesperada")

    for event in block.get("events") or []:
        label = "ict3.event:" + str(event.get("event_id", "?"))
        _check_section(event, _event_fields(event), label, issues)
        if event.get("entry_authorized") is not False:
            issues.append(label + ".entry_authorized: debe ser false")
        if event.get("mode") not in (None, MODE):
            issues.append(label + ".mode: politica inesperada")
        for key in ("observed_at", "state_time", "retest_at", "defense_at",
                    "m5_structure_at", "m1_structure_at", "stop_observed_at"):
            _check_time(event.get(key), label + "." + key, cutoff, issues)
        for item in event.get("target_liquidity") or []:
            _check_section(item, LIQUIDITY, label + ".liquidez", issues)
            _check_time(item.get("observed_at"), label + ".liquidez.observed_at", cutoff, issues)
        for step in event.get("transition_history") or []:
            _check_section(step, TRANSITION, label + ".transicion", issues)
            _check_time(step.get("at"), label + ".transicion.at", cutoff, issues)

    load = block.get("load")
    if isinstance(load, dict):
        _check_section(load, LOAD, "ict3.load", issues)
        _check_section(load.get("coverage"), COVERAGE, "ict3.load.coverage", issues)
        for key in ("last_closed_m5", "last_closed_m1"):
            _check_time(load.get(key), "ict3.load." + key, cutoff, issues)
        if load.get("load_reason") == "NOT_USED_M15_AUTHORITY":
            if block.get("authority_timeframes") != list(AUTHORITY_TIMEFRAMES):
                issues.append("ict3.authority_timeframes: obligatorio en el perfil activo")
            for key in ("m5_loaded", "m1_loaded"):
                if load.get(key) is not False:
                    issues.append("ict3.load." + key + ": debe ser false en el perfil activo")
            for key in ("last_closed_m5", "last_closed_m1"):
                if load.get(key) is not None:
                    issues.append("ict3.load." + key + ": debe ser null en el perfil activo")
            coverage = load.get("coverage")
            expected_coverage = {
                "m5_bars_closed": 0, "m1_bars_closed": 0,
                "m5_first_closed": None, "m1_first_closed": None,
                "events_requested": 0,
            }
            if isinstance(coverage, dict):
                for key, expected in expected_coverage.items():
                    if coverage.get(key) != expected:
                        issues.append("ict3.load.coverage." + key + ": valor no permitido en el perfil activo")
            for event in block.get("events") or []:
                for key in ACTIVE_FLOW_DISALLOWED_FIELDS.intersection(event):
                    issues.append("ict3.event:" + str(event.get("event_id", "?"))
                                  + "." + key + ": campo no permitido en el perfil activo")
    return issues


def assert_valid(block, *, cutoff=None):
    """Lanza AssertionError si el bloque no cumple el contrato."""
    issues = validate(block, cutoff=cutoff)
    if issues:
        raise AssertionError("; ".join(issues))
    return True


def classify_wait(block):
    """Clasifica la espera de un evento para consumidores y tipos de interfaz."""
    load = block.get("load") or {}
    reason = str(load.get("load_reason") or "")
    events = block.get("events") or []
    if reason == "NOT_USED_M15_AUTHORITY":
        if any(event.get("current_state") == "ACCEPTED_BREAK_WAIT_RETEST"
               or "RETEST_NOT_OBSERVED" in (event.get("pending_evidence") or [])
               for event in events):
            return "SIN_RETEST"
        if any(event.get("current_state") == "RETESTING_POI" for event in events):
            return "M15_RETEST_OBSERVED"
        return "OBSERVATION_ONLY"
    if reason == "NOT_REQUESTED_NO_M15_RETEST" or any(
            event.get("current_state") == "ACCEPTED_BREAK_WAIT_RETEST"
            for event in events):
        return "SIN_RETEST"
    if reason.startswith("LOWER_SOURCE_") or reason in (
            "NO_CLOSED_M5_BARS_AT_CUTOFF", "M1_BARS_UNAVAILABLE_M5_USED"):
        return "DATOS_AUSENTES"
    for event in events:
        pending = event.get("pending_evidence") or []
        if "RETEST_NOT_OBSERVED" in pending:
            return "SIN_RETEST"
        if "M5_M1_CONFIRMATION_NOT_LOADED" in pending:
            return "DATOS_AUSENTES"
        if pending:
            return "EVIDENCIA_INSUFICIENTE"
    return "SIN_ESPERA"


__all__ = [
    "CONTRACT_VERSION", "SCHEMA_VERSION", "MODE", "AUTHORITY_TIMEFRAMES",
    "OPTIONAL_TOP_LEVEL", "FORBIDDEN_KEYS", "Field",
    "TOP_LEVEL", "EVENT", "LOAD", "COVERAGE", "TRANSITION", "LIQUIDITY",
    "CATALOG", "CONFIRMATION_FIELDS", "LEGACY_BREAK_FIELDS", "WAIT_CASES", "describe", "validate",
    "assert_valid", "classify_wait",
]
