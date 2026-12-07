"""Avisos locales para cierres nuevos y cambios confirmados de conexión."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import logging
import subprocess
from threading import RLock
from zoneinfo import ZoneInfo

from diario import DATA, read_json, save_json
from sesiones import notify_windows
from motor_smc.setup_alerts import book_notice, ict_notice

LOG = logging.getLogger(__name__)
MAX_AGE = 180
VALIDITY_SECONDS = 900
EC = ZoneInfo('America/Guayaquil')
MODELS = {"turtle_soup": "Turtle Soup", "reversal": "Giro por barrido", "continuation": "Continuación"}
HISTORY_SCHEMA = "ict3.notification-history/2"
HISTORY_RETENTION = timedelta(days=14)


class MarketNotices:
    def __init__(self, notifier=notify_windows, path=DATA / "avisos-motor.json"):
        self.notifier = notifier
        self.path = path
        self.watermarks = {}
        self.connection = {}
        self.setup_checks = {}
        self._history_lock = RLock()

    @staticmethod
    def _clock(when, offset):
        return datetime.fromtimestamp(when - offset, timezone.utc).astimezone(EC)

    @classmethod
    def _line(cls, plan, digits, offset, compact=False):
        fmt = lambda number: f"{number:.{digits}f}"
        side = "Compra" if plan["side"] == 1 else "Venta"
        model = MODELS.get(plan.get("model"))
        source = plan["source"]
        stamp = cls._clock(plan["confirmed"], offset)
        until = cls._clock(plan["confirmed"] + VALIDITY_SECONDS, offset)
        time = stamp.strftime("%H:%M") + "-" + until.strftime("%H:%M")
        if compact:
            source = "L22" if source == "Libro 22" else "ICT3"
            side = side[0]
        else:
            side = side + (" / " + model if model else "")
        amounts = [f"{source} {side}", f"Ref {fmt(plan['entry'])}", f"SL {fmt(plan['stop'])}"]
        for i, (target, rr) in enumerate(plan["targets"], 1):
            tag = "TP" if len(plan["targets"]) == 1 else f"TP{i}"
            amounts.append(f"{tag} {fmt(target)} {rr:.2f}R")
        if plan["zone"] and not compact:
            kind, low, high = plan["zone"]
            amounts.append(f"{kind} {fmt(low)}-{fmt(high)}")
        return " | ".join(amounts + [time + (" EC" if not compact else "")])

    def _history(self, now):
        """Load the v2 delivery ledger, treating legacy event keys as delivered."""
        raw = read_json(self.path, {})
        if raw is None:
            raw = {}
        if not isinstance(raw, dict):
            raise ValueError("Historial de notificaciones inválido; se conserva sin sobrescribir.")
        if raw.get("schema_version") == HISTORY_SCHEMA:
            delivered = raw.get("delivered", {})
            pending = raw.get("pending", {})
            if not isinstance(delivered, dict) or not isinstance(pending, dict):
                raise ValueError("Ledger de notificaciones corrupto; se conserva sin sobrescribir.")
            if any(not isinstance(key, str) or type(value) not in (int, float)
                   for key, value in delivered.items()):
                raise ValueError("Clave de entrega inválida; se conserva el historial sin sobrescribir.")
            if any(not isinstance(key, str) or not isinstance(row, dict)
                   or type(row.get("expires_at")) not in (int, float)
                   or not isinstance(row.get("keys"), list)
                   or any(not isinstance(item, str) for item in row["keys"])
                   or not isinstance(row.get("title"), str)
                   or not isinstance(row.get("message"), str)
                   or type(row.get("attempts")) is not int or row["attempts"] < 0
                   for key, row in pending.items()):
                raise ValueError("Aviso pendiente inválido; se conserva el historial sin sobrescribir.")
        elif "schema_version" in raw:
            raise ValueError("Versión de historial de notificaciones no compatible.")
        else:
            # Older releases persisted event_key -> timestamp after trying a send.
            if any(not isinstance(key, str) or type(value) not in (int, float)
                   for key, value in raw.items()):
                raise ValueError("Historial antiguo inválido; se conserva sin sobrescribir.")
            delivered = dict(raw)
            pending = {}
        cutoff = now.timestamp() - HISTORY_RETENTION.total_seconds()
        delivered = {key: value for key, value in delivered.items()
                     if value >= cutoff}
        return {"schema_version": HISTORY_SCHEMA, "delivered": delivered, "pending": pending}

    def _save_history(self, history):
        save_json(self.path, history)

    @staticmethod
    def _delivery_key(keys):
        return sha256("\n".join(sorted(keys)).encode("utf-8")).hexdigest()

    def _deliver_pending(self, history, now):
        """Retry valid pending batches; mark keys delivered only after success."""
        changed = False
        for delivery_id, row in list(history["pending"].items()):
            if row["expires_at"] <= now.timestamp():
                del history["pending"][delivery_id]
                changed = True
                continue
            try:
                result = self.notifier(row["title"], row["message"])
                if isinstance(result, subprocess.Popen):
                    try:
                        return_code = result.wait(timeout=12)
                    except subprocess.TimeoutExpired as exc:
                        result.terminate()
                        result.wait(timeout=2)
                        raise RuntimeError("El transporte de Windows excedió 12 segundos.") from exc
                    if return_code != 0:
                        raise RuntimeError(f"El transporte de Windows terminó con código {return_code}.")
                if result is False:
                    raise RuntimeError("El transporte de notificaciones informó fallo.")
            except (OSError, RuntimeError, ValueError, TypeError) as exc:
                row["attempts"] = int(row.get("attempts", 0)) + 1
                row["last_attempt_at"] = now.timestamp()
                row["last_error"] = str(exc)[:500]
                changed = True
                LOG.exception("No se pudo entregar un aviso pendiente")
                continue
            delivered_at = now.timestamp()
            for key in row.get("keys", []):
                if isinstance(key, str):
                    history["delivered"][key] = delivered_at
            del history["pending"][delivery_id]
            changed = True
        if changed:
            self._save_history(history)
        return changed

    def publish_setups(self, candidates, symbol, now, offset, digits):
        try:
            with self._history_lock:
                history = self._history(now)
                self._deliver_pending(history, now)
                pending_keys = {key for row in history["pending"].values()
                                for key in row.get("keys", [])}
                candidates = [(key, plan) for key, plan in candidates
                              if key not in history["delivered"] and key not in pending_keys]
                if not candidates:
                    return None
                keys = [key for key, _ in candidates]
                plans = [plan for _, plan in candidates]
                lines = [self._line(plan, digits, offset, compact=len(plans) > 1)
                         for plan in plans]
                message = "\n".join(lines[:2])
                if len(plans) > 2:
                    message += f"\n+{len(plans)-2} (Monitor M15)"
                title = f"SMC 3.0 | {symbol} M15 | Solo observacion"
                delivery_id = self._delivery_key(keys)
                expires_at = min(plan["confirmed"] + VALIDITY_SECONDS for plan in plans)
                if expires_at <= now.timestamp():
                    return None
                history["pending"][delivery_id] = {
                    "keys": keys, "title": title, "message": message,
                    "created_at": now.timestamp(), "expires_at": expires_at,
                    "attempts": 0,
                }
                self._save_history(history)
                self._deliver_pending(history, now)
                if all(key in history["delivered"] for key in keys):
                    return {"at": now.isoformat(),
                            "plans": [self._line(plan, digits, offset) for plan in plans]}
                return None
        except (OSError, RuntimeError, ValueError, AttributeError, TypeError):
            LOG.exception("No se pudo registrar o mostrar un aviso del motor")
            return None

    def observe_analysis(self, identity, analysis, now, offset, tick_age, *,
                         ict_setups=(), digits=5, lower_status="not_needed"):
        symbol = analysis["symbol"]
        scope = (identity, symbol)
        closed = analysis["asof"]
        previous = self.watermarks.get(scope)
        self.watermarks[scope] = max(previous or closed, closed)
        status = self.setup_checks.setdefault(symbol, {})
        status.update(checked_at=now.isoformat(), closed=closed, lower=lower_status)
        age = now.timestamp() + offset - closed if offset is not None else None
        if (age is not None and 0 <= age <= MAX_AGE and tick_age is not None
                and -2 <= tick_age <= MAX_AGE):
            try:
                with self._history_lock:
                    history = self._history(now)
                    self._deliver_pending(history, now)
            except (OSError, RuntimeError, ValueError, TypeError):
                LOG.exception("No se pudo reintentar avisos pendientes")
        if previous is None:
            status["state"] = "baseline_silent"
            return
        if closed <= previous or offset is None or tick_age is None:
            status["state"] = "unchanged_or_no_clock"
            return
        if not (0 <= age <= MAX_AGE and -2 <= tick_age <= MAX_AGE):
            status["state"] = "stale"
            return
        status["state"] = "observing"

        account_tag = sha256(repr(identity).encode()).hexdigest()[:16]
        candidates = {}
        for setup in analysis.get("book22", []):
            plan = book_notice(setup, closed)
            if plan and plan["model"] in MODELS:
                key = f"{account_tag}/{symbol}/{plan['id']}/{closed}"
                candidates[key] = plan
        for event, reference in ict_setups:
            plan = ict_notice(event, reference, closed)
            if plan and previous < plan["confirmed"] <= closed and (
                    now.timestamp() + offset < plan["confirmed"] + VALIDITY_SECONDS):
                key = f"{account_tag}/{symbol}/ict3/{plan['id']}"
                candidates[key] = plan

        if candidates:
            notice = self.publish_setups(candidates.items(), symbol, now, offset, digits)
            if notice:
                status["last_notice"] = notice

    def setup_status(self, symbol):
        return self.setup_checks.get(symbol, {}).copy()

    def observe_connection(self, identity, connected, now):
        # The first successful read establishes the baseline without a notice.
        state = self.connection.get(identity)
        if state is None:
            if connected:
                self.connection[identity] = (True, None, 0)
            return
        stable, since, count = state
        if connected == stable:
            self.connection[identity] = (stable, None, 0)
            return
        since, count = since or now, count + 1
        seconds = (now - since).total_seconds()
        if count < 3 or seconds < (30 if connected else 90):
            self.connection[identity] = (stable, since, count)
            return

        self.connection[identity] = (connected, None, 0)
        try:
            self.notifier("SMC 3.0 · conexión MT5", "Conexión recuperada." if connected else
                          "MT5 sigue sin conexión. El panel conserva el último análisis disponible.")
        except (OSError, RuntimeError, ValueError):
            LOG.exception("No se pudo mostrar el aviso de conexión")
