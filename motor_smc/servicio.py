"""Actualiza el panel por instrumento y marco mientras la vista está abierta."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
import logging
from threading import Condition, Thread
from time import monotonic

from diario import DATA, MT5ConnectionError, config, read_json, save_json, workspace_key
from ict import BAR_COUNT, PROFILE, SECONDS, analyze_bars, closed_frame, complete_ict_observation, read_bars
from sesiones import OpeningMonitor, mt5_offset
from motor_smc.instrumentos import ALERT_SYMBOLS, read_instrument_catalog, symbols_from_catalog
from motor_smc.setup_alerts import current_setups, recent_retests
from motor_smc.mt5_feed import closed_signature, read_daily_close, read_market_head, read_watch_heads
from watchlist import SCHEMA_VERSION as WATCHLIST_SCHEMA, build_watchlist

LOG = logging.getLogger(__name__)
POLL_SECONDS = 8
LEASE_SECONDS = 90
MAX_SCOPES = 6
DAILY_STEP_SECONDS = 25
WATCH_POLL_SECONDS = 35
WATCH_BATCH_SIZE = 5
RECOVERY_BATCH_SIZE = 4
ENGINE_STALL_SECONDS = 180
MONITOR_STATE_PATH = DATA / "ict3-monitor-state.json"
MIN_STATE_EPOCH = 1_577_836_800  # 2020-01-01 UTC; rejects test values and malformed clocks.
MAX_CLOCK_SKEW_SECONDS = 86400
MAX_ACTIVE_RADAR_AGE_SECONDS = 86400


@dataclass
class PanelScope:
    used_at: float
    due_at: float = 0
    signature: tuple = ()
    opening_signature: tuple = ()
    payload: dict = field(default_factory=dict)
    account: tuple = ()
    broker_clock: tuple = ()
    calendar_date: object = None


class MarketPanel:
    def __init__(self, settings=config, head=read_market_head, bars=read_bars, analysis=analyze_bars,
                 openings=None, clock=lambda: datetime.now(timezone.utc), daily=read_daily_close, notices=None,
                 watch_heads=read_watch_heads, state_path=MONITOR_STATE_PATH,
                 catalog_reader=read_instrument_catalog):
        self.settings = settings
        self.head = head
        self.bars = bars
        self.analysis = analysis
        self.openings = openings or OpeningMonitor().read
        self.clock = clock
        self.daily = daily
        self.notices = notices
        self.watch_heads = watch_heads
        self.catalog_reader = catalog_reader
        self.supported_symbols = symbols_from_catalog(self.catalog_reader())
        self.catalog_refreshed_at = self.clock().isoformat()
        self.catalog_error = None
        # Monitor the complete instrument catalog exposed by this ICT server.
        # The radar is derived from engine events; symbols are not preselected
        # as candidate setups.
        self.watch_scopes = tuple((symbol, "M15") for symbol in self.supported_symbols) if notices is not None else ()
        self.scopes = {key: PanelScope(float("-inf")) for key in self.watch_scopes}
        self.universe_rows = {}
        self.universe_index = 0
        self.universe_account = ()
        self.state_path = state_path
        try:
            saved_state = read_json(state_path, {}) if state_path else {}
        except (OSError, ValueError, TypeError):
            LOG.exception("No se pudo recuperar el estado persistente del monitor ICT 3.0")
            saved_state = {}
        self.state_persistence_error = None
        saved_radar = saved_state.get("radar") if isinstance(saved_state, dict) else None
        saved_cutoff = saved_state.get("radar_cutoff") if isinstance(saved_state, dict) else None
        saved_checkpoints = saved_state.get("processing_checkpoints", {}) if isinstance(saved_state, dict) else {}
        now = int(self.clock().timestamp())
        state_envelope_valid = (isinstance(saved_state, dict)
                                and saved_state.get("schema_version") == "ict3.monitor-state/1.0"
                                and isinstance(saved_checkpoints, dict)
                                and all(symbol in self.supported_symbols and type(value) is int
                                        and MIN_STATE_EPOCH <= value < 4102444800
                                        and value <= now + MAX_CLOCK_SKEW_SECONDS
                                        for symbol, value in saved_checkpoints.items()))
        self.processing_checkpoints = saved_checkpoints if state_envelope_valid else {}
        saved_offset = (saved_radar.get("broker_clock_offset_seconds", 0)
                        if isinstance(saved_radar, dict) else None)
        cutoff_valid = (type(saved_cutoff) is int and MIN_STATE_EPOCH <= saved_cutoff < 4102444800
                        and type(saved_offset) is int and abs(saved_offset) <= MAX_CLOCK_SKEW_SECONDS
                        and now + saved_offset - MAX_ACTIVE_RADAR_AGE_SECONDS <= saved_cutoff
                        and saved_cutoff <= now + saved_offset + MAX_CLOCK_SKEW_SECONDS)
        scenarios = saved_radar.get("scenarios") if isinstance(saved_radar, dict) else None
        scenarios_valid = (cutoff_valid and isinstance(scenarios, list)
                           and all(isinstance(row, dict)
                                   and row.get("mode") == "OBSERVE_ONLY_NO_ORDER"
                                   and row.get("entry_authorized") is False
                                   and type(row.get("expiry_utc")) is int
                                   and MIN_STATE_EPOCH <= row["expiry_utc"] <= saved_cutoff + 86400
                                   for row in scenarios))
        radar_valid = (state_envelope_valid and isinstance(saved_radar, dict)
                       and saved_radar.get("mode") == "OBSERVE_ONLY_NO_ORDER"
                       and saved_radar.get("entry_authorized") is False
                       and cutoff_valid and scenarios_valid)
        self.radar = saved_radar if radar_valid else None
        self.radar_cutoff = saved_cutoff if radar_valid else None
        self.restored_radar = self.radar is not None
        self.next_daily_at = monotonic() + DAILY_STEP_SECONDS
        self.condition = Condition()
        self.stopping = False
        self.last_engine_tick = None
        self.thread = Thread(target=self.run, name="smc-market-panel")

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.begin_shutdown()
        self.thread.join()
        if self.state_persistence_error:
            self._persist_monitor_state()
            if self.state_persistence_error:
                raise RuntimeError("No se pudo confirmar el último checkpoint del monitor ICT 3.0.")

    def begin_shutdown(self):
        with self.condition:
            self.stopping = True
            self.condition.notify()

    def engine_status(self):
        tick = self.last_engine_tick
        elapsed = max(0, monotonic() - tick) if tick is not None else None
        if self.stopping:
            state = "STOPPING"
        elif tick is None:
            state = "STARTING"
        elif not self.thread.is_alive() or elapsed > ENGINE_STALL_SECONDS:
            state = "STALLED"
        else:
            state = "LIVE"
        return {"state": state, "heartbeat_age_seconds": round(elapsed, 2) if elapsed is not None else None}

    def read(self, symbol, frame):
        workspace_key(symbol, frame)
        if symbol not in self.supported_symbols:
            raise ValueError("El motor admite únicamente los activos confirmados de MT5.")
        key = (symbol, frame)
        now = monotonic()
        with self.condition:
            scope = self.scopes.get(key)
            if scope is None:
                views = self.scopes.keys() - self.watch_scopes
                if len(views) >= MAX_SCOPES:
                    del self.scopes[min(views, key=lambda item: self.scopes[item].used_at)]
                scope = self.scopes[key] = PanelScope(now)
                self.condition.notify()
            elif now - scope.used_at >= LEASE_SECONDS:
                scope.due_at = now
                self.condition.notify()
            scope.used_at = now
            result = scope.payload.copy()
        if not result:
            return {"state": "loading", "symbol": symbol, "frame": frame}
        observation = result.get("last_success")
        interval = WATCH_POLL_SECONDS if key in self.watch_scopes else POLL_SECONDS
        if observation and (self.clock() - datetime.fromisoformat(observation)).total_seconds() > 3 * interval:
            result["state"] = "stale"
        return {"symbol": symbol, "frame": frame, **result}

    def universe(self):
        with self.condition:
            data = {"total": len(self.supported_symbols), "assets": self.universe_rows.copy(),
                    "instrument_universe": self._catalog_status()}
            if self.watch_scopes:
                data["intraday"] = {symbol: self.watch_status(self.scopes[symbol, frame].payload, symbol)
                                    for symbol, frame in self.watch_scopes}
        return data

    def watchlist(self):
        """Cached radar. Never recomputes here: only the M15 close flow does."""
        with self.condition:
            if self.radar is None:
                return {"schema_version": WATCHLIST_SCHEMA, "status": "NO_RADAR_YET",
                        "mode": "OBSERVE_ONLY_NO_ORDER", "entry_authorized": False,
                        "scenarios": [], "gaps": [],
                        "instrument_universe": self._catalog_status()}
            result = dict(self.radar)
            states = [self.scopes[key].payload.get("state") for key in self.watch_scopes]
            initialized = all(self.scopes[key].payload.get("last_success")
                              for key in self.watch_scopes)
            stale = bool(self.catalog_error) or (self.restored_radar and not initialized)
            stale = stale or any(state in ("stale", "unavailable") for state in states)
            result["radar_cutoff_utc"] = self.radar_cutoff
            result["mode"] = "OBSERVE_ONLY_NO_ORDER"
            result["entry_authorized"] = False
            result["feed_state"] = "stale" if stale else "current"
            result["radar_stale"] = stale
            result["state_persistence"] = "ERROR" if self.state_persistence_error else "AVAILABLE"
            if self.state_persistence_error:
                result["state_persistence_error"] = self.state_persistence_error
            result["instrument_universe"] = self._catalog_status()
            return result

    def _catalog_status(self):
        return {"source": "ict3_server_catalog", "state": "STALE" if self.catalog_error else "CURRENT",
                "supported_count": len(self.supported_symbols),
                "refreshed_at": self.catalog_refreshed_at,
                "error": self.catalog_error}

    def _refresh_supported_universe(self):
        """Re-read the exact catalog exposed by /api/poi-universe per M15 scan."""
        try:
            latest = symbols_from_catalog(self.catalog_reader())
        except (OSError, RuntimeError, ValueError, TypeError, KeyError) as exc:
            self.catalog_error = str(exc)
            LOG.exception("No se pudo actualizar el universo ICT3 desde su catálogo de servidor")
            return ()

        with self.condition:
            previous = set(self.supported_symbols)
            added = tuple(symbol for symbol in latest if symbol not in previous)
            removed = previous - set(latest)
            self.supported_symbols = latest
            self.watch_scopes = (tuple((symbol, "M15") for symbol in latest)
                                 if self.notices is not None else ())
            for symbol in removed:
                self.scopes.pop((symbol, "M15"), None)
                self.universe_rows.pop(symbol, None)
            for symbol in added:
                self.scopes[(symbol, "M15")] = PanelScope(float("-inf"))
            self.universe_index %= len(latest)
            self.catalog_refreshed_at = self.clock().isoformat()
            self.catalog_error = None
            return added

    def _rebuild_radar(self, cutoff):
        """Forward the panel's closed M15 payloads to the shared builder."""
        rows = {}
        for (symbol, frame), scope in self.scopes.items():
            if frame != "M15" or symbol not in self.supported_symbols:
                continue
            payload = scope.payload or {}
            analysis = payload.get("analysis") or {}
            if not analysis:
                continue
            rows[symbol] = {
                "analysis": analysis,
                "freshness_status": payload.get("state") or "UNKNOWN",
                "last_closed": payload.get("m15_closed"),
                "coverage_present": True,
                "feed_supported": True,
                "auto_watch": True,
                "fvg_context": analysis.get("fvg_context"),
            }
        for symbol in self.supported_symbols:
            if symbol not in rows:
                rows[symbol] = {"analysis": {}, "freshness_status": "UNAVAILABLE",
                                "last_closed": None, "coverage_present": False,
                                "feed_supported": True, "auto_watch": False,
                                "fvg_context": None}
        self.radar = build_watchlist(cutoff_utc=cutoff, symbols=rows,
                                     previous=self.radar, source="local_m15_close",
                                     broker_offset_seconds=self._radar_offset())
        self.radar_cutoff = int(cutoff)
        for symbol, row in rows.items():
            payload = self.scopes.get((symbol, "M15"))
            payload = payload.payload if payload else {}
            closed = (row.get("analysis") or {}).get("latest_closed")
            if (closed is not None and payload.get("state") == "current"
                    and payload.get("recovery", {}).get("state") == "COMPLETE"
                    and (payload.get("analysis") or {}).get("asof") == closed):
                self.processing_checkpoints[symbol] = int(closed)
        self._persist_monitor_state()
        self.restored_radar = False

    def _persist_monitor_state(self):
        if not self.state_path:
            return
        try:
            save_json(self.state_path, {
                "schema_version": "ict3.monitor-state/1.0",
                "radar": self.radar,
                "radar_cutoff": self.radar_cutoff,
                "processing_checkpoints": self.processing_checkpoints,
            })
            self.state_persistence_error = None
        except (OSError, TypeError, ValueError) as exc:
            self.state_persistence_error = str(exc)
            LOG.exception("No se pudo guardar el checkpoint del monitor ICT 3.0")

    def _replay_m15_closes(self, symbol, frame, source, result, scope, latest_closed,
                           *, settings, now, offset, tick_age, digits):
        """Process real closed M15 bars after the persisted checkpoint in order.

        A bounded batch keeps the monitor responsive. A checkpoint advances only
        after the engine returns evidence for that exact close and the present
        MT5 quote is fresh. Missing bars are never synthesized.
        """
        if frame != "M15" or (symbol, frame) not in self.watch_scopes:
            raw = self.analysis(symbol, frame, source)
            result["analysis"], lower, lower_error = complete_ict_observation(
                raw, digits, lambda: self.bars(settings, symbol, ("M5", "M1")))
            result["analysis_at"] = self.clock().isoformat()
            return result

        checkpoint = self.processing_checkpoints.get(symbol)
        fresh = (offset is not None and tick_age is not None and -2 <= tick_age <= 180
                 and type(latest_closed) is int and latest_closed >= MIN_STATE_EPOCH)
        if not fresh:
            result["recovery"] = {"state": "PAUSED", "reason": "MT5_DATA_STALE_OR_CLOCK_UNVERIFIED",
                                  "checkpoint": checkpoint}
            try:
                raw = self.analysis(symbol, frame, source, cutoff=latest_closed)
                result["analysis"], _, _ = complete_ict_observation(raw, digits, lambda: None,
                                                                     cutoff=latest_closed)
                result["analysis_at"] = self.clock().isoformat()
            except (RuntimeError, OSError, ValueError, TypeError, KeyError, IndexError) as exc:
                result.setdefault("errors", {})["ict"] = str(exc)
            return result

        m15_rows = source[2].get("M15", ())
        closed = closed_frame(m15_rows, "M15")
        available = [int(value) for value in closed["closed"].tolist()
                     if int(value) <= latest_closed]
        if not available or available[-1] != latest_closed:
            result["recovery"] = {"state": "PAUSED", "reason": "CLOSED_M15_HISTORY_NOT_CONFIRMED",
                                  "checkpoint": checkpoint, "latest_closed": latest_closed}
            result.setdefault("errors", {})["recovery"] = "MT5 history does not confirm the current closed M15."
            return result
        if checkpoint is not None and checkpoint < available[0] and latest_closed > checkpoint:
            result["recovery"] = {"state": "BLOCKED", "reason": "CHECKPOINT_BEFORE_AVAILABLE_HISTORY",
                                  "checkpoint": checkpoint, "oldest_available": available[0],
                                  "latest_closed": latest_closed}
            result.setdefault("errors", {})["recovery"] = (
                "The requested checkpoint predates the actual MT5 history returned; "
                "no checkpoint was advanced.")
            return result

        targets = ([value for value in available if value > checkpoint]
                   if checkpoint is not None else [latest_closed])
        pending_total = len(targets)
        display_only = not targets
        batch = targets[:RECOVERY_BATCH_SIZE]
        if display_only:
            # Recompute the current snapshot when higher-timeframe data changes,
            # while leaving the already-processed M15 watermark unchanged.
            batch = [latest_closed]
            pending_total = 0

        lower_cache = {}

        def load_lower():
            if "source" not in lower_cache:
                lower_cache["source"] = self.bars(settings, symbol, ("M5", "M1"))
            return lower_cache["source"]

        final = None
        processed = checkpoint
        try:
            for target in batch:
                raw = self.analysis(symbol, frame, source, cutoff=target)
                if raw.get("asof") != target or raw.get("latest_closed") != target:
                    raise RuntimeError("ICT analysis did not return evidence for the requested closed M15.")
                analyzed, lower, lower_error = complete_ict_observation(
                    raw, digits, load_lower, cutoff=target)
                completed = self.clock()
                ict_setups, lower_status = [], "not_needed"
                if recent_retests(raw, target):
                    if lower_error or lower is None:
                        lower_status = "lower_unavailable"
                    else:
                        try:
                            ict_setups = current_setups(raw, lower, target, digits)
                            lower_status = "checked"
                        except (RuntimeError, OSError, ValueError, TypeError, KeyError, IndexError):
                            lower_status = "lower_unavailable"
                if self.notices and not display_only:
                    quote_age = tick_age + (completed - now).total_seconds()
                    self.notices.observe_analysis(scope.account, analyzed, completed, offset, quote_age,
                                                  ict_setups=ict_setups, digits=digits,
                                                  lower_status=lower_status)
                if not display_only:
                    processed = target
                    self.processing_checkpoints[symbol] = target
                    self._persist_monitor_state()
                final = analyzed
        except (RuntimeError, OSError, ValueError, TypeError, KeyError, IndexError) as exc:
            result["recovery"] = {"state": "PAUSED", "reason": "ENGINE_OR_DATA_ERROR",
                                  "checkpoint": processed, "pending": pending_total,
                                  "error": str(exc)}
            result.setdefault("errors", {})["recovery"] = str(exc)
            return result

        # For an unchanged checkpoint, the caller may still need fresh H4/D1
        # context. It is a read-only recomputation, not another close event.
        if final is None or (checkpoint is not None and pending_total == 0):
            raw = self.analysis(symbol, frame, source, cutoff=latest_closed)
            if raw.get("asof") == latest_closed and raw.get("latest_closed") == latest_closed:
                final, lower, lower_error = complete_ict_observation(
                    raw, digits, load_lower, cutoff=latest_closed)
        result["analysis"] = final or {}
        result["analysis_at"] = self.clock().isoformat()
        pending = max(0, pending_total - len([target for target in batch if target > (checkpoint or 0)]))
        result["recovery"] = {"state": "IN_PROGRESS" if pending else "COMPLETE",
                              "checkpoint": self.processing_checkpoints.get(symbol),
                              "pending": pending,
                              "oldest_available": available[0],
                              "latest_closed": latest_closed}
        return result

    def _radar_offset(self):
        for scope in self.scopes.values():
            value = (scope.payload or {}).get("broker_clock_offset_seconds")
            if value is not None:
                return value
        return 0

    def watch_status(self, payload, symbol=None):
        closed = payload.get("m15_closed")
        analyzed = payload.get("analysis", {}).get("asof")
        checked = payload.get("last_success")
        elapsed = (self.clock() - datetime.fromisoformat(checked)).total_seconds() if checked else None
        state = payload.get("state", "loading")
        if elapsed is not None and (elapsed > 3 * WATCH_POLL_SECONDS or closed != analyzed):
            state = "stale"
        return {"state": state, "closed": closed, "analyzed": analyzed, "checked_at": checked,
                "analysis_at": payload.get("analysis_at"), "errors": payload.get("errors", {}),
                "recovery": payload.get("recovery"),
                "setup_alerts": self.notices.setup_status(symbol) if symbol and self.notices else {}}

    def run(self):
        while True:
            with self.condition:
                if self.stopping:
                    return
                now = monotonic()
                self.last_engine_tick = now
                self.scopes = {key: scope for key, scope in self.scopes.items()
                               if key in self.watch_scopes or now - scope.used_at < LEASE_SECONDS}
                queue = sorted(self.scopes.items(), key=lambda item: item[1].due_at)
                due = queue[0][1].due_at if queue else float("inf")
                scan_daily = self.next_daily_at <= now and (due > now or now - self.next_daily_at > 90)
                if not scan_daily and due > now:
                    self.condition.wait(timeout=min(due, self.next_daily_at) - now)
                    continue
                batch = []
                if not scan_daily:
                    key, scope = queue[0]
                    if key in self.watch_scopes and now - scope.used_at >= LEASE_SECONDS:
                        for candidate, pending in queue:
                            if (len(batch) >= WATCH_BATCH_SIZE or pending.due_at > now or
                                    candidate not in self.watch_scopes or now - pending.used_at < LEASE_SECONDS):
                                break
                            batch.append((candidate, pending))
            if scan_daily:
                self.refresh_universe()
                continue
            if batch:
                self.refresh_watch_batch(batch)
                continue
            payload = self.refresh(*key, scope)
            with self.condition:
                scope.payload = payload
                scope.due_at = monotonic() + POLL_SECONDS

    def refresh_watch_batch(self, batch):
        added = self._refresh_supported_universe()
        batch = [(key, scope) for key, scope in batch if key in self.watch_scopes]
        if added:
            queued = list(batch)
            present = {key for key, _ in queued}
            for symbol in added:
                key = (symbol, "M15")
                if key not in present and len(queued) < WATCH_BATCH_SIZE:
                    queued.append((key, self.scopes[key]))
            batch = queued
        settings = None
        try:
            settings = self.settings()
            heads = self.watch_heads(settings, [key[0] for key, _ in batch])
        except (RuntimeError, ValueError, KeyError, OSError) as exc:
            heads = {key[0]: exc for key, _ in batch}
        for (symbol, frame), scope in batch:
            payload = self.refresh(symbol, frame, scope, probe=heads[symbol], settings=settings)
            with self.condition:
                scope.payload = payload
                cutoff = payload.get("m15_closed")
                if (cutoff and payload.get("state") == "current"
                        and payload.get("recovery", {}).get("state") == "COMPLETE"
                        and payload.get("analysis", {}).get("asof") == cutoff
                        and cutoff != self.radar_cutoff):
                    self._rebuild_radar(cutoff)
                scope.due_at = monotonic() + (POLL_SECONDS if monotonic() - scope.used_at < LEASE_SECONDS
                                              else WATCH_POLL_SECONDS)

    def refresh_universe(self):
        if not self.supported_symbols:
            self.next_daily_at = monotonic() + DAILY_STEP_SECONDS
            return
        symbol = self.supported_symbols[self.universe_index]
        with self.condition:
            result = self.universe_rows.get(symbol, {}).copy()
        try:
            settings = self.settings()
            identity = (settings["terminal"], settings["server"], settings["login"])
            if identity != self.universe_account:
                with self.condition:
                    self.universe_rows.clear()
                self.universe_account = identity
                result = {}
            result["last_closed"] = self.daily(settings, symbol)
            result["error"] = None
        except (RuntimeError, ValueError, KeyError, OSError) as exc:
            result["error"] = str(exc)
        with self.condition:
            self.universe_rows[symbol] = {**result, "checked_at": self.clock().isoformat()}
        self.universe_index = (self.universe_index + 1) % len(self.supported_symbols)
        self.next_daily_at = monotonic() + DAILY_STEP_SECONDS

    def refresh(self, symbol, frame, scope, *, probe=None, settings=None):
        now = self.clock()
        result = {**scope.payload, "checked_at": now.isoformat()}
        errors = {}
        watch = (symbol, frame) in self.watch_scopes
        connection_probe = watch and symbol == "EURUSD"
        try:
            settings = self.settings() if settings is None else settings
            identity = (settings["terminal"], settings["server"], settings["login"])
            if identity != scope.account:
                scope.account = identity
                scope.signature = scope.opening_signature = ()
                scope.broker_clock = ()
                scope.calendar_date = None
                result = {"checked_at": now.isoformat()}
            if isinstance(probe, Exception):
                raise probe
            heads, last_tick, clock_tick = self.head(settings, symbol, frame) if probe is None else probe
        except Exception as exc:
            if isinstance(exc, MT5ConnectionError) and connection_probe and scope.account:
                self.notices.observe_connection(scope.account, False, now)
            if not isinstance(exc, (RuntimeError, OSError, ValueError)):
                LOG.exception("Error leyendo MT5 para %s/%s", symbol, frame)
            return {**result, "state": "stale" if result.get("chart") else "unavailable",
                    "errors": {"mt5": str(exc)}}
        if connection_probe:
            self.notices.observe_connection(scope.account, True, now)

        observed = mt5_offset(clock_tick, now) if clock_tick is not None else None
        if observed is not None:
            result["broker_clock_offset_seconds"] = observed
            scope.broker_clock = (now.date(), observed)
        offset = scope.broker_clock[1] if scope.broker_clock and scope.broker_clock[0] == now.date() else None
        tick_age = int(now.timestamp()) + offset - last_tick if offset is not None and last_tick is not None else None
        result.update(last_success=now.isoformat(), last_tick_mt5=last_tick, quote_age=tick_age)
        previous, current = heads["M15"]
        result["m15_closed"] = min(previous[0] + SECONDS["M15"], current[0])
        signature = closed_signature(heads)
        daily_refresh = scope.calendar_date != now.date()
        checkpoint = self.processing_checkpoints.get(symbol) if watch else None
        recovery_due = bool(watch and frame == "M15" and checkpoint is not None
                            and checkpoint < result["m15_closed"])
        if (signature != tuple(item for item in scope.signature if item[0] in heads)
                or daily_refresh or recovery_due):
            try:
                source = self.bars(settings, symbol, tuple(dict.fromkeys((*PROFILE, frame))))
                digits, _, history, _ = source
                result["chart"] = {"digits": digits, "rows": history[frame][-BAR_COUNT:]}
                raw_analysis = None
                scope.signature = closed_signature(history)
                scope.calendar_date = now.date()
                previous, current = history["M15"][-2:]
                result["m15_closed"] = min(previous[0] + SECONDS["M15"], current[0])
                if watch:
                    result = self._replay_m15_closes(symbol, frame, source, result, scope,
                                                     result["m15_closed"], settings=settings, now=now, offset=offset,
                                                     tick_age=tick_age, digits=digits)
                else:
                    raw_analysis = self.analysis(symbol, frame, source)
                    result["analysis"], _, _ = complete_ict_observation(
                        raw_analysis, digits, lambda: self.bars(settings, symbol, ("M5", "M1")))
                    result["analysis_at"] = self.clock().isoformat()
            except Exception as exc:
                LOG.warning("Análisis de %s/%s pendiente: %s", symbol, frame, exc)
                errors["ict"] = str(exc)
        else:
            chart = result["chart"]
            # The closed signature matches, so only the forming candle changed.
            result["chart"] = {"digits": chart["digits"], "rows": (*chart["rows"][:-1], heads[frame][-1])}

        opening_key = (now.date(), heads["M15"][0], heads["M15"][1][0])
        if (probe is None or symbol in ALERT_SYMBOLS) and opening_key != scope.opening_signature:
            try:
                result["openings"] = self.openings(now, symbol)
                scope.opening_signature = opening_key
            except (RuntimeError, ValueError, OSError) as exc:
                errors["openings"] = str(exc)
        result["errors"] = errors
        quiet = last_tick is None or (tick_age if tick_age is not None else int(now.timestamp()) - last_tick) > 180
        recovery_incomplete = result.get("recovery", {}).get("state") in {"IN_PROGRESS", "PAUSED", "BLOCKED"}
        result["state"] = "stale" if errors or quiet or recovery_incomplete else "current"
        return result
