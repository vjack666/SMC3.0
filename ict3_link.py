"""Enlace causal y máquina de estados M15 de ICT 3.0 (solo observación).

Este módulo es deliberadamente independiente de ``ict.py`` y de ``test_ict.py``:
consume eventos de ruptura ya producidos por ``daily_break_studies`` y objetos
FVG/OB M15 producidos por ``build_ltf_canonical_feed`` de la revisión fijada
``f453bf2``. No crea zonas propias, no lee marcos por debajo de M15, no calcula entrada, stop,
objetivo, lotaje ni órdenes.

Tarea 2 -- asociación causal
----------------------------
Para cada ruptura aceptada se examinan todas las zonas M15 canónicas y se
conserva un registro de auditoría por zona en ``poi_candidates`` con:
``zone_id, kind, direction, low, high, confirmed_at, first_touch_at,
association_reason, rejected_reason``. Una zona es candidata válida cuando:

1. su ``origin_tf`` es M15;
2. su dirección es la misma que la de la ruptura;
3. su ``confirmation_time`` es conocida y ``<= cutoff`` (zona confirmada
   después del corte es invisible);
4. su **impulso** pertenece a la secuencia de ruptura.

Ventana causal documentada (no cercanía por precio):

    CAUSAL_IMPULSE_RULE

El impulsor es la vela de desplazamiento del FVG (``meta["middle_bar"]``) o la
vela de ``followthrough`` del OB (``meta["followthrough"]``), con ``confirmation_bar``
como respaldo. Debe caer en el intervalo cerrado de barras M15
``[signal_bar, accept_bar]``, donde ``signal_bar`` es la vela del primer cierre
fuera (``signal_open``) y ``accept_bar`` la del segundo cierre fuera
(``accept_open`` / ``accept_time``). La pertenencia se mide por índice de vela
cerrada, no por distancia entre el precio de la zona y el nivel roto. La
confirmación de la zona puede ocurrir una vela después del impulso siempre que
ya esté cerrada en el corte; la zona se hace visible solo desde entonces.

Un toque anterior a la confirmación de la zona nunca cuenta: ``first_touch_at``
se recompute sobre velas cerradas con índice estrictamente posterior a la
confirmación, sin fiarse de un ``first_touch_time`` heredado del objeto que
pudiera provenir de un corte posterior.

La primaria queda fijada por el primer cierre en que una POI era elegible
para la ruptura ya aceptada. Solo entre POIs elegibles en el mismo cierre,
se conserva el desempate por impulso mas reciente y una identidad de mercado.
Las nuevas POIs vinculadas son secundarias con un ciclo de vida independiente.
Si falta el prefijo que permite reconstruir la asignacion, el enlace queda
sin primaria y explicita la ausencia de historial, en vez de promover otra.

Tarea 3 -- máquina de estados M15
---------------------------------
Transiciones sobre velas cerradas ``closed <= cutoff``:

* ``RETESTING_POI``: primer contacto (rango de la vela toca ``[low, high]``,
  comparación inclusiva) posterior a la confirmación de la zona primaria.
* ``ACCEPTANCE_LOST``: cierre M15 de vuelta dentro de PDH/PDL tras la
  aceptación y antes de un retest válido.
* ``POI_INVALID``: cierre que atraviesa el límite estructural de la zona en
  contra de la dirección (``close < low`` si dirección +1; ``close > high`` si -1).
  Se evalúa **desde la confirmación de la zona**, aunque no haya habido contacto
  geométrico previo: un gap que salta la zona también la invalida.
* ``EXPANSION_NO_ENTRY``: sin retest al cierre exacto de la mayor ventana
  configurada. Es un estado **terminal** de este evento: un toque en velas
  posteriores al horizonte no puede reabrir el setup ni reescribirlo como
  ``RETESTING_POI``. Las ventanas 4/8/16/32 M15 se publican como resultados
  comparables en ``window_results``; usar la mayor como horizonte de la
  afirmación observable no constituye una regla normativa validada.

Precedencia determinista (C6), evaluada en orden sobre cada vela cerrada mientras
el estado siga siendo ``ACCEPTED``:

1. pérdida del nivel diario roto (``close <= level`` si +1, ``close >= level``
   si -1) antes de cualquier retest → ``ACCEPTANCE_LOST``;
2. tránsito del límite estructural de la POI conservando el nivel roto →
   ``POI_INVALID``;
3. contacto con ``[low, high]`` → ``RETESTING_POI``.

Así, si un mismo cierre pierde el nivel diario **y** atraviesa la zona, gana
``ACCEPTANCE_LOST``; si atraviesa la POI pero conserva el nivel roto, gana
``POI_INVALID``. La precedencia se aplica de forma simétrica para +1 y -1.

``transition_history`` conserva ``from, to, at, reason`` en orden cronológico,
producido en un único recorrido de velas. ``at`` es siempre el cierre de una
vela M15 ya cerrada. No se registran transiciones duplicadas por permanencia
fuera del nivel. Cada ventana de ``window_results`` se deriva únicamente de
transiciones con ``at <= horizon`` de esa ventana (y ``retest_within`` respeta
el mismo límite), de modo que ningún estado de ventana depende de evidencia
posterior a su propio horizonte.
"""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import pandas as pd

M15_SECONDS = 900
DEFAULT_OBSERVATION_WINDOWS = (4, 8, 16, 32)
ACCEPTED = "ACCEPTED_BREAK_WAIT_RETEST"
RETESTING = "RETESTING_POI"
ACCEPTANCE_LOST = "ACCEPTANCE_LOST"
POI_INVALID = "POI_INVALID"
EXPANSION = "EXPANSION_NO_ENTRY"

CAUSAL_IMPULSE_RULE = (
    "La vela impulsora de la zona (middle_bar/displacement del FVG o "
    "followthrough del OB) debe caer en la secuencia de ruptura "
    "[signal_open, accept_time] inclusive, medida por índice de vela M15 "
    "cerrada; no se usa cercanía por precio."
)

_REJECT_NOT_M15 = "not_m15_zone"
_REJECT_NO_CONFIRMATION = "confirmation_time_unavailable"
_REJECT_OPPOSITE = "opposite_direction"
_REJECT_NO_IMPULSE = "impulse_bar_unavailable"
_REJECT_NO_SEQUENCE = "break_sequence_unavailable"
_REJECT_BEFORE = "impulse_before_break_sequence"
_REJECT_AFTER = "impulse_after_break_sequence"


# --------------------------------------------------------------------------- #
# utilidades temporales                                                        #
# --------------------------------------------------------------------------- #

def _epoch(value):
    """Epoch seconds for ints, floats, pandas/datetimes or ISO strings."""
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    if hasattr(value, "timestamp"):
        try:
            return int(value.timestamp())
        except (TypeError, ValueError, OSError, OverflowError):
            pass
    try:
        return int(pd.Timestamp(value, tz="UTC").timestamp())
    except (TypeError, ValueError, OverflowError):
        return None


def _closed_frame(m15_frame, cutoff=None):
    """Copy of the M15 frame truncated to ``closed <= cutoff``, 0-based index."""
    if m15_frame is None or len(m15_frame) == 0:
        base = m15_frame.iloc[0:0].copy() if m15_frame is not None else pd.DataFrame()
        if "_closed_epoch" not in base.columns:
            base["_closed_epoch"] = pd.Series(dtype="int64")
        return base
    frame = m15_frame.copy().reset_index(drop=True)
    if "closed" in frame.columns:
        frame["_closed_epoch"] = frame["closed"].map(_epoch)
    elif "time" in frame.columns:
        frame["_closed_epoch"] = frame["time"].map(_epoch)
    else:
        raise ValueError("El marco M15 debe tener 'closed' o 'time'.")
    if cutoff is not None:
        frame = frame.loc[frame["_closed_epoch"] <= int(cutoff)].reset_index(drop=True)
    return frame


def _bar_index(frame, *, opened=None, closed=None):
    """Index of the M15 bar with that opening (preferred) or closing epoch."""
    if opened is not None and "opened" in frame.columns:
        hits = frame.index[frame["opened"].map(_epoch) == int(opened)].tolist()
        if hits:
            return int(hits[0])
    if closed is not None and len(frame):
        target = int(closed)
        hits = frame.index[frame["_closed_epoch"] == target].tolist()
        if hits:
            return int(hits[-1])
    return None


def _zone_kind(obj):
    value = getattr(getattr(obj, "type", None), "value", None)
    if value == "FVG":
        return "FVG"
    if value in ("ORDER_BLOCK", "OB"):
        return "OB"
    return str(value or "")


def _impulse_in_frame(obj, kind, confirmation_bar, frame):
    # The canonical object's indexes can be relative to a different window.
    # Translate the impulse using its small offset from the confirmation
    # timestamp, which was resolved against the current input by epoch.
    meta = getattr(obj, "meta", None) or {}
    obj_confirmation = getattr(obj, "confirmation_bar", None)
    relative_impulse = meta.get("middle_bar" if kind == "FVG" else "followthrough")
    if relative_impulse is None:
        index = confirmation_bar
    elif obj_confirmation is None:
        return None
    else:
        index = confirmation_bar + int(relative_impulse) - int(obj_confirmation)
    return index if 0 <= index < len(frame) else None


def _zone_id(obj, candidate):
    # Use market data, never canonical bar index (which changes every refresh).
    # Normalise floating-point arithmetic noise around exact quoted bounds.
    seed = "|".join(map(str, (str(getattr(obj, "symbol", "")).upper(), "M15",
                              candidate["kind"], candidate["direction"],
                              candidate["confirmed_at"], format(candidate["low"], ".12g"),
                              format(candidate["high"], ".12g"))))
    return "poi_" + sha256(seed.encode("utf-8")).hexdigest()[:20]


def _through(close, candidate):
    return (float(close) < candidate["low"] if candidate["direction"] == 1
            else float(close) > candidate["high"])


def _zone_lifecycle(frame, candidate):
    # Use post-confirmation closes; adverse-close wins over retest on the parent.
    first_touch = invalidated = None
    later = frame.loc[frame["_closed_epoch"] > candidate["confirmed_at"]]
    for at, lo, hi, close in later[["_closed_epoch", "low", "high", "close"]].itertuples(index=False, name=None):
        if first_touch is None and lo <= candidate["high"] and hi >= candidate["low"]:
            first_touch = int(at)  # geometric observation, not an authorized retest
        if _through(close, candidate):
            invalidated = int(at)
            break
    return {
        "first_touch_at": first_touch,
        "invalidated_at": invalidated,
        "invalidation_reason": "close_through_structural_boundary_against_direction"
        if invalidated is not None else None,
        "lifecycle_state": ("INVALIDATED" if invalidated is not None else
                            "TOUCHED" if first_touch is not None else "CONFIRMED_UNTOUCHED"),
    }


def _history_reason(frame, signal, accept, accept_time):
    if accept is None or signal is None or signal < 1 or accept < signal:
        return "break_or_zone_formation_prefix_missing"
    seen = frame.iloc[signal - 1:accept + 1]["_closed_epoch"].tolist()
    if seen[-1] != int(accept_time):
        return "acceptance_close_missing"
    if any(b - a != M15_SECONDS for a, b in zip(seen, seen[1:])):
        return "gap_in_break_or_zone_formation_prefix"
    return None


def _overlaps(row, low, high):
    return float(row["low"]) <= high and float(row["high"]) >= low


def _reject(candidate, reason):
    candidate["rejected_reason"] = reason
    return candidate


def _new_candidate(obj, kind):
    candidate = {
        "source_zone_id": str(getattr(obj, "id", "")),  # legacy diagnostic only
        "kind": kind,
        "direction": int(getattr(obj, "direction", 0)),
        "low": float(getattr(obj, "zone_low", 0.0)),
        "high": float(getattr(obj, "zone_high", 0.0)),
        "confirmed_at": _epoch(getattr(obj, "confirmation_time", None)),
        "first_touch_at": None,
        "invalidated_at": None,
        "invalidation_reason": None,
        "lifecycle_state": None,
        "role": "not_linked",
        "impulse_at": None,
        "eligible_at": None,
        "association_reason": None,
        "rejected_reason": None,
    }
    candidate["zone_id"] = _zone_id(obj, candidate)
    return candidate


# --------------------------------------------------------------------------- #
# Tarea 2 -- asociación causal                                                 #
# --------------------------------------------------------------------------- #

def associate_pois(event, zones, m15_frame, cutoff, *, observation_windows=DEFAULT_OBSERVATION_WINDOWS):
    """Link one accepted break to the causal M15 FVG/OB canonically produced.

    ``zones`` must be the ``["zones"]["M15"]`` list of ``build_ltf_canonical_feed``.
    All evidence is recomputed from bars closed at ``cutoff`` so a prefix replay
    equals the same instant of the full series.
    """
    cutoff = int(cutoff)
    frame = _closed_frame(m15_frame, cutoff)
    direction = int(event["direction"])
    level = float(event["level"])
    signal_open = int(event["signal_open"])
    accept_time = int(event.get("accept_time", event.get("state_time", cutoff)))
    accept_open = event.get("accept_open")
    signal_bar = _bar_index(frame, opened=signal_open, closed=event.get("signal_close"))
    accept_bar = _bar_index(frame, opened=accept_open, closed=accept_time)
    missing_history = _history_reason(frame, signal_bar, accept_bar, accept_time)
    if not missing_history and accept_time + M15_SECONDS <= cutoff:
        # The impulse at acceptance can first yield an FVG on the next close.
        # If that close is missing, its primary/wait transitions cannot be
        # safely reconstructed for this event.
        if _bar_index(frame, closed=accept_time + M15_SECONDS) is None:
            missing_history = "first_post_acceptance_close_missing"

    candidates = []
    seen = set()
    for obj in zones or ():
        if str(getattr(obj, "origin_tf", "")).upper() != "M15":
            continue
        kind = _zone_kind(obj)
        candidate = _new_candidate(obj, kind)
        confirmed_at = candidate["confirmed_at"]
        if confirmed_at is not None and confirmed_at > cutoff:
            continue  # not yet knowable: do not publish geometry or identity
        key = candidate["zone_id"]
        if key in seen:
            continue
        seen.add(key)
        confirmation_bar = _bar_index(frame, closed=confirmed_at)

        if confirmed_at is None:
            _reject(candidate, _REJECT_NO_CONFIRMATION)
        elif missing_history:
            _reject(candidate, _REJECT_NO_SEQUENCE)
        elif confirmation_bar is None:
            _reject(candidate, "confirmation_candle_not_in_closed_history")
        elif candidate["direction"] != direction:
            _reject(candidate, _REJECT_OPPOSITE)
        else:
            impulse = _impulse_in_frame(obj, kind, confirmation_bar, frame)
            if impulse is None:
                _reject(candidate, _REJECT_NO_IMPULSE)
            elif impulse < signal_bar:
                _reject(candidate, _REJECT_BEFORE)
            elif impulse > accept_bar:
                _reject(candidate, _REJECT_AFTER)
            else:
                candidate["impulse_at"] = int(frame.iloc[impulse]["_closed_epoch"])
                candidate["eligible_at"] = max(accept_time, confirmed_at)
                candidate.update(_zone_lifecycle(frame, candidate))
                candidate["association_reason"] = (
                    f"same_direction; impulse_bar={impulse} in_break_sequence=[{signal_bar},{accept_bar}]; "
                    f"confirmed_at={confirmed_at}<=cutoff={cutoff}"
                )
        candidates.append(candidate)

    ordered = sorted((row for row in candidates if row["association_reason"]), key=lambda row: (
        row["eligible_at"], -row["impulse_at"], row["zone_id"]))
    for index, row in enumerate(ordered):
        row["role"] = "primary" if not index else "secondary"
    primary = ordered[0]["zone_id"] if ordered else None
    with_poi = primary is not None

    return {
        "event_id": event.get("event_id"),
        # estado principal intacto: el enlace no lo promueve ni lo sustituye.
        "state": event.get("state", ACCEPTED),
        "link_state": ("history_unavailable" if missing_history else
                       "accepted_with_poi" if with_poi else "accepted_without_poi"),
        "continuity_status": ("PRIMARY_HISTORY_UNAVAILABLE" if missing_history else
                              "RECONSTRUCTED_FROM_CLOSED_HISTORY"),
        "continuity_reason": missing_history,
        "accepted_with_poi": with_poi,
        "accepted_without_poi": not with_poi,
        "mode": "OBSERVE_ONLY_NO_ORDER",
        "direction": direction,
        "level_name": event.get("level_name"),
        "level": level,
        "signal_open": signal_open,
        "accept_open": int(accept_open) if accept_open is not None else None,
        "accept_time": accept_time,
        "causal_window": {
            "from_open": signal_open,
            "to_closed": accept_time,
            "from_bar": signal_bar,
            "to_bar": accept_bar,
            "rule": CAUSAL_IMPULSE_RULE,
        },
        "poi_candidates": candidates,
        "primary_poi": primary,
        "selection_reason": "first_causally_eligible_zone" if primary else None,
        "observation_windows": [int(w) for w in observation_windows],
        "transition_history": [],
        "current_state": event.get("state", ACCEPTED),
        "window_results": {},
        "retest_at": None,
    }


# --------------------------------------------------------------------------- #
# Tarea 3 -- máquina de estados M15                                             #
# --------------------------------------------------------------------------- #

def advance_state(link, m15_frame, cutoff, *, observation_windows=None):
    """Advance the observation state machine using only bars closed at cutoff.

    Transitions are produced in chronological order in a single pass over the
    closed bars. At the exact close of the widest observation window, an
    untouched setup becomes ``EXPANSION_NO_ENTRY``: a terminal state, so a
    later touch cannot rewrite it. Each window result is derived only from
    transitions at or before that window's own horizon.
    """
    cutoff = int(cutoff)
    result = deepcopy(link)
    windows = tuple(int(w) for w in (observation_windows or result.get("observation_windows")
                                     or DEFAULT_OBSERVATION_WINDOWS))
    result["observation_windows"] = list(windows)
    result["transition_history"] = []
    result["window_results"] = {}
    result["current_state"] = result["state"]
    result["retest_at"] = None

    frame = _closed_frame(m15_frame, cutoff)
    state = result["state"]
    accept_bar = _bar_index(frame, opened=result.get("accept_open"), closed=result.get("accept_time"))
    level = float(result["level"])
    direction = int(result["direction"])
    primary = next((row for row in result["poi_candidates"]
                    if row["zone_id"] == result.get("primary_poi")), None)
    history = []

    def transition(to, at, reason):
        nonlocal state
        history.append({"from": state, "to": to, "at": int(at), "reason": reason})
        state = to

    max_width = max(windows) if windows else None
    max_horizon_index = (accept_bar + max_width
                         if accept_bar is not None and max_width is not None else None)
    expansion_reason = "no_retest_within_max_observation_window_comparable_results"

    # Preserve the established no-POI behavior: without an attached primary
    # the accepted break is still waiting, not a new terminal/entry policy.
    if primary is not None and accept_bar is not None:
        confirmed_index = _bar_index(frame, closed=primary["confirmed_at"])
        start = max(accept_bar + 1, confirmed_index + 1)
        if (max_horizon_index is not None and max_horizon_index < len(frame)
                and max_horizon_index < start and state == ACCEPTED):
            transition(EXPANSION, int(frame.iloc[max_horizon_index]["_closed_epoch"]), expansion_reason)
        for index in range(start, len(frame)):
            if state in (ACCEPTANCE_LOST, POI_INVALID, EXPANSION):
                break
            row = frame.iloc[index]
            closed = int(row["_closed_epoch"])
            close = float(row["close"])
            back_inside = close <= level if direction == 1 else close >= level
            if state == ACCEPTED and back_inside:
                transition(ACCEPTANCE_LOST, closed, "m15_close_back_inside_level_before_retest")
                break
            if closed > primary["confirmed_at"]:
                if _through(close, primary):
                    transition(POI_INVALID, closed, "close_through_structural_boundary_against_direction")
                    break
                if state == ACCEPTED and _overlaps(row, primary["low"], primary["high"]):
                    result["retest_at"] = closed
                    transition(RETESTING, closed, "first_touch_after_confirmation")
            if state == ACCEPTED and index == max_horizon_index:
                transition(EXPANSION, closed, expansion_reason)
                break

    if history and state in (ACCEPTANCE_LOST, EXPANSION):
        terminal = history[-1]["at"]
        # Loss/expiry at or before a candidate becomes eligible cannot assign
        # it retrospectively. An established primary is never promoted away.
        for candidate in result["poi_candidates"]:
            if candidate["eligible_at"] is not None and candidate["eligible_at"] > terminal:
                candidate["role"] = "after_terminal"
        if primary is not None and primary["role"] == "after_terminal":
            primary = None
            result.update(primary_poi=None, accepted_with_poi=False, accepted_without_poi=True,
                          link_state="accepted_without_poi", selection_reason=None)

    # Comparable observation windows, all measured in closed M15 bars after
    # the acceptance bar. No window is declared normative by this module.
    # Every window is derived only from transitions at or before its horizon:
    # an invalidation after a window's horizon cannot leak back into it (C5).
    for width in windows:
        scope = frame.iloc[accept_bar + 1: accept_bar + 1 + width] if accept_bar is not None else frame.iloc[0:0]
        complete = len(scope) == width
        horizon = int(scope.iloc[-1]["_closed_epoch"]) if complete else None
        effective_horizon = (horizon if horizon is not None
                             else (int(frame.iloc[-1]["_closed_epoch"]) if len(frame) else cutoff))
        touch_within = any(item["to"] == RETESTING and item["at"] <= effective_horizon
                           for item in history)
        within = [item for item in history if item["at"] <= effective_horizon]
        if within:
            window_state = within[-1]["to"]
        elif (complete and primary is not None and not touch_within
              and primary["eligible_at"] <= effective_horizon):
            # No transition yet at this horizon but the window is complete and
            # untouched: the comparable "no entry here" state, with no future
            # evidence involved.
            window_state = EXPANSION
        else:
            window_state = result["state"]
        result["window_results"][str(width)] = {
            "window_bars": width,
            "retest_within": touch_within,
            "state": window_state,
            "bars_observed": len(scope),
            "window_complete": complete,
            "horizon": horizon,
        }

    result["transition_history"] = history
    result["current_state"] = state
    return result


def build_ict3_link(event, zones, m15_frame, cutoff, *, observation_windows=DEFAULT_OBSERVATION_WINDOWS):
    """Tarea 2 + Tarea 3 for a single accepted break."""
    link = associate_pois(event, zones, m15_frame, cutoff,
                          observation_windows=observation_windows)
    return advance_state(link, m15_frame, cutoff, observation_windows=observation_windows)


def link_breaks(events, zones, m15_frame, cutoff, *, observation_windows=DEFAULT_OBSERVATION_WINDOWS):
    """Apply the link and state machine to a sequence of accepted breaks."""
    return [build_ict3_link(event, zones, m15_frame, cutoff,
                            observation_windows=observation_windows)
            for event in events]


__all__ = [
    "M15_SECONDS", "DEFAULT_OBSERVATION_WINDOWS", "CAUSAL_IMPULSE_RULE",
    "ACCEPTED", "RETESTING", "ACCEPTANCE_LOST", "POI_INVALID", "EXPANSION",
    "associate_pois", "advance_state", "build_ict3_link", "link_breaks",
]
