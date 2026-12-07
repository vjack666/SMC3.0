"""Server-owned New York snapshot scheduler (America/New_York wall clock)."""
import importlib.util
import logging
import sys
from datetime import datetime, time, timedelta
from pathlib import Path
from threading import Event, Lock, Thread
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
NY = ZoneInfo("America/New_York")
START = time(8, 16)
END = time(8, 30)
LOG = logging.getLogger(__name__)


def next_run(now):
    """Return the next weekday 08:16 New York time, handling DST via IANA."""
    now = now.astimezone(NY)
    candidate = datetime.combine(now.date(), START, NY)
    if now.weekday() < 5 and candidate <= now < datetime.combine(now.date(), END, NY):
        return now
    if candidate <= now:
        candidate += timedelta(days=1)
    while candidate.weekday() >= 5:
        candidate += timedelta(days=1)
    return candidate


class NewYorkSnapshotService:
    def __init__(self, repo=ROOT, runner=None, clock=None):
        self.repo = Path(repo).resolve()
        self.runner = runner
        self.clock = clock or (lambda: datetime.now(NY))
        self._lock = Lock()
        self._stop = Event()
        self._thread = Thread(target=self._run, name="ict3-newyork-snapshot")
        self._started = False
        self._last_run_date = None
        self._last_attempt = None
        self._status = {"state": "STOPPED", "timezone": "America/New_York",
                        "scheduled_time": "08:16", "window_end": "08:30",
                        "session_date": None, "next_run": None,
                        "last_run_at": None, "snapshot_id": None, "error": None,
                        "latest_commit": None, "verified_remote": False}

    def __enter__(self):
        if not self._started:
            self._started = True
            self._thread.start()
        return self

    def __exit__(self, *_):
        self.begin_shutdown()
        if self._started:
            self._thread.join()
        if self._last_attempt is not None:
            result = self.status()
            LOG.warning("Cierre ICT 3.0: snapshot NY sesión=%s estado=%s verificado=%s id=%s detalle=%s",
                        result["session_date"], result["state"], result["verified_remote"],
                        result["snapshot_id"], result["error"])

    def begin_shutdown(self):
        self._stop.set()

    def status(self):
        with self._lock:
            result = dict(self._status)
        result["enabled"] = True
        return result

    def _set(self, **values):
        with self._lock:
            self._status.update(values)

    def _ny_tools(self):
        tools = self.repo / "tools" / "ny"
        path = str(tools)
        if path not in sys.path:
            sys.path.insert(0, path)
        return tools

    def _already_published(self, session_date, *, allow_newer=False):
        self._ny_tools()
        import publish_newyork
        return publish_newyork.verified_remote_publication(
            self.repo, session_date, allow_newer=allow_newer)

    def _invoke(self):
        if self.runner:
            return self.runner
        # London also uses a module called run_daily. Load this exact NY file,
        # never whichever global run_daily happened to be imported first.
        ny_runner = self._ny_tools() / "run_daily.py"
        spec = importlib.util.spec_from_file_location("_ict3_newyork_scheduled_runner", ny_runner)
        if spec is None or spec.loader is None:
            raise RuntimeError("no se pudo cargar el runner NY")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.run_current_session

    def _attempt(self, now, session_date):
        if self._stop.is_set():
            return
        self._last_attempt = now
        self._set(state="RUNNING", session_date=session_date, last_run_at=now.isoformat(), error=None,
                  latest_commit=None, verified_remote=False, snapshot_id=None)
        try:
            try:
                existing = self._already_published(session_date)
            except Exception:
                # MT5 can still produce a local snapshot while Git is down.
                # The publisher checks remote integrity anew before any push.
                existing = None
            if existing and existing.get("verified_remote") is True:
                state, proof = "SKIPPED_ALREADY_PUBLISHED", existing
            else:
                result = self._invoke()(self.repo, scheduled=True)
                wanted = result.get("status") if isinstance(result, dict) else None
                if wanted not in {"PUBLISHED", "SUPERSEDED"}:
                    raise RuntimeError("runner NY no confirmo publicacion remota")
                proof = self._already_published(session_date, allow_newer=True)
                if (not proof or proof.get("verified_remote") is not True
                        or proof.get("snapshot_id") != result.get("snapshot_id")):
                    raise RuntimeError("no hay prueba remota independiente para esta sesion NY")
                state = proof["status"]
            self._last_run_date = session_date
            self._set(state=state, session_date=session_date, snapshot_id=proof["snapshot_id"],
                      latest_commit=proof["latest_commit"], verified_remote=True, error=None)
        except Exception as exc:
            try:
                import freshness
                error = freshness.sanitize_reason(exc)
            except Exception:
                error = type(exc).__name__
            self._set(state="FAILED", session_date=session_date, error=error,
                      latest_commit=None, verified_remote=False)

    def _run(self):
        while not self._stop.is_set():
            now = self.clock().astimezone(NY)
            session_date = now.date().isoformat()
            due = next_run(now)
            with self._lock:
                current_state = self._status.get("state")
            missed = (now.weekday() < 5 and now.time().replace(tzinfo=None) >= END
                      and current_state == "FAILED")
            if missed:
                self._last_run_date = session_date
                self._set(state="MISSED_WINDOW", session_date=session_date,
                          error="reintentos agotados al cerrar la ventana 08:16-08:30")
            elif self._last_run_date != session_date and current_state != "FAILED":
                self._set(state="WAITING", timezone="America/New_York",
                          scheduled_time="08:16", window_end="08:30",
                          session_date=session_date, next_run=due.isoformat(),
                          latest_commit=None, verified_remote=False, snapshot_id=None)
            if now.weekday() < 5 and START <= now.time().replace(tzinfo=None) < END:
                if (self._last_run_date != session_date
                        and (self._last_attempt is None
                             or (now - self._last_attempt).total_seconds() >= 60)):
                    self._attempt(now, session_date)
            now = self.clock().astimezone(NY)
            due = next_run(now)
            seconds = max(1, min(60, int((due - now).total_seconds())))
            self._stop.wait(seconds)
