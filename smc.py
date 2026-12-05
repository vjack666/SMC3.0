import argparse
from contextlib import nullcontext
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import socket
import sys
from threading import Event, Thread
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from account_state import MONITOR_SETTINGS_FILE, account_state
from diario import (DATA, ROOT, MT5ConnectionBusyError, MT5ConnectionError, chart, config, connection,
                    journal_view, read_journal, read_json, save_json, sync, workspace_key)
from ict import SYMBOL, ict_chart
from ict3_weekend import weekend_period
from poi_history import date_cutoff, scan_poi_history
from sesiones import OpeningMonitor, notify_windows
from motor_smc.instrumentos import CATALOG, SYMBOL_GROUPS
from motor_smc.servicio import MarketPanel
from motor_smc.avisos import MarketNotices
from motor_smc.grafo_trading import describe as trading_graph_status
from motor_smc.ny_snapshot import NewYorkSnapshotService

PORT = 8766
LOCAL = f"127.0.0.1:{PORT}"
MARKS = DATA / "marcajes.json"
OPENINGS = OpeningMonitor()
_BOUND_SETTINGS = None
SERVER_STARTED_AT = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
INSTANCE_ID = os.environ.get("ICT3_INSTANCE_ID") or uuid4().hex
SOURCE_REVISION_AT_START = None
ASSETS = {"/": ("index.html", "text/html; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/style.css": ("style.css", "text/css; charset=utf-8")}


def runtime_config():
    return dict(_BOUND_SETTINGS) if _BOUND_SETTINGS is not None else config()


def monitor_settings():
    """Scoped opt-in is local to smc, never read by independent exporters."""
    path = DATA / MONITOR_SETTINGS_FILE
    if path.exists():
        chosen = read_json(path)
        if not isinstance(chosen, dict) or account_state(DATA, chosen) is None:
            raise ValueError("Configuracion dedicada del monitor MT5 invalida.")
        return chosen
    try:
        return config()
    except (OSError, RuntimeError, ValueError):
        return {}  # Preserve disconnected diagnostics for an unconfigured legacy install.


def local_account_metadata(payload):
    if _BOUND_SETTINGS is None:
        return payload
    return {**payload, "mt5_account_mode": _BOUND_SETTINGS["trade_mode"],
            "feed_scope": "LOCAL_ACCOUNT_ONLY"}


def bind_runtime(settings):
    """Select paths without moving or adopting any legacy evidence."""
    global _BOUND_SETTINGS, OPENINGS, MARKS
    scoped = account_state(DATA, settings)
    if scoped is None:
        return MarketPanel(notices=MarketNotices())
    _BOUND_SETTINGS = dict(settings)
    MARKS = scoped.chart_notes
    def titled_notice(title, message):
        return notify_windows(f'[{settings["trade_mode"]}] {title}', message)

    OPENINGS = OpeningMonitor(notifier=titled_notice, path=scoped.opening_notices, settings=runtime_config)
    return MarketPanel(settings=runtime_config, openings=OPENINGS.read, state_path=scoped.monitor,
                       notices=MarketNotices(notifier=titled_notice, path=scoped.motor_notices))


def update_notes(request):
    key = workspace_key(request["symbol"], request["tf"])
    store = read_json(MARKS, {})
    marks = store.setdefault(key, [])
    action = request["action"]
    if action == "add":
        if len(marks) >= 500:
            raise ValueError("Límite de 500 marcajes para este gráfico.")
        kind, first, second = request["kind"], request["first"], request.get("second")
        if kind not in {"POI", "Nivel", "Tendencia", "Idea"}:
            raise ValueError("Herramienta desconocida.")
        if first is None or (second is not None) != (kind in {"POI", "Tendencia"}):
            raise ValueError("Cantidad de puntos inválida.")
        for point in (first, second) if second is not None else (first,):
            if (not isinstance(point["t"], int) or not 0 < point["t"] < 4102444800
                    or not isinstance(point["p"], (float, int)) or not -1e8 < point["p"] < 1e8):
                raise ValueError("Punto de marcaje inválido.")
        marks.append({"id": uuid4().hex, "kind": kind, "first": first, "second": second,
                      "label": str(request.get("label", ""))[:500]})
    elif action == "delete":
        store[key] = [mark for mark in marks if mark["id"] != request["id"]]
        if not store[key]:
            del store[key]
    elif action == "update":
        for mark in marks:
            if mark["id"] == request["id"]:
                mark["label"] = str(request["label"])[:500]
                break
    else:
        raise ValueError("Acción desconocida.")
    save_json(MARKS, store)
    return store


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, content, mime="application/json"):
        encoded = (json.dumps(content, ensure_ascii=False).encode()
                   if mime == "application/json" else content)
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(encoded)

    def route(self):
        if self.headers.get("Host") != LOCAL:
            return self.reply(403, {"error": "Usa la dirección local del proyecto."})
        url = urlsplit(self.path)
        if self.server.draining.is_set():
            return self.reply(503, {"error": "ICT 3.0 está finalizando tareas antes del cierre."})
        if self.command == "GET":
            if url.path in ASSETS:
                file, mime = ASSETS[url.path]
                return self.reply(200, (ROOT / file).read_bytes(), mime)
            if url.path == "/api/market":
                query = parse_qs(url.query)
                symbol = query.get("symbol", [""])[0]
                frame = query.get("tf", [""])[0]
                return self.reply(200, local_account_metadata({
                    **self.server.market.read(symbol, frame), "weekly_state": weekly_state(),
                }))
            if url.path == "/api/market-universe":
                return self.reply(200, local_account_metadata(self.server.market.universe()))
            if url.path == "/api/watchlist":
                return self.reply(200, local_account_metadata(self.server.market.watchlist()))
            if url.path == "/api/health":
                return self.reply(200, server_health(self.server.market))
            if url.path == "/api/graph":
                return self.reply(200, trading_graph_status())
            if url.path == "/api/ny-snapshot":
                service = self.server.ny_snapshot
                return self.reply(200, service.status() if service else
                                  {"enabled": False, "state": "DISABLED"})
            if url.path in {"/api/chart", "/api/ict"}:
                query = parse_qs(url.query)
                symbol = query.get("symbol", [""])[0]
                frame = query.get("tf", [""])[0]
                if url.path == "/api/chart":
                    return self.reply(200, local_account_metadata(chart(runtime_config(), symbol, frame)))
                cutoff = int(query["at"][0]) if "at" in query else None
                if cutoff is not None and not 0 < cutoff < 4102444800:
                    raise ValueError("Corte de revisión inválido.")
                return self.reply(200, local_account_metadata(ict_chart(runtime_config(), symbol, frame, cutoff)))
            if url.path == "/api/poi-universe":
                return self.reply(200, CATALOG)
            if url.path == "/api/poi-history":
                query = parse_qs(url.query)
                symbols = query.get("symbol", [])
                group = query.get("group", [None])[0]
                if group is not None:
                    if symbols or group not in SYMBOL_GROUPS:
                        raise ValueError("Selecciona un grupo de MT5 o símbolos explícitos.")
                    symbols = SYMBOL_GROUPS[group]
                if "at" in query and "date" in query:
                    raise ValueError("Indica un solo corte.")
                cutoff = (int(query["at"][0]) if "at" in query else
                          date_cutoff(query["date"][0]) if "date" in query else None)
                summary = query.get("summary") == ["1"]
                return self.reply(200, local_account_metadata(
                    scan_poi_history(runtime_config(), symbols, cutoff, summary=summary)))
            if url.path == "/api/journal":
                return self.reply(200, local_account_metadata({"journal": journal_view(read_journal(runtime_config()))}))
            if url.path == "/api/openings":
                symbol = parse_qs(url.query).get("symbol", [SYMBOL])[0]
                return self.reply(200, local_account_metadata(OPENINGS.read(datetime.now(timezone.utc), symbol)))
            if url.path == "/api/notes":
                return self.reply(200, read_json(MARKS, {}))
        elif self.command == "POST":
            if self.headers.get("Origin") != f"http://{LOCAL}":
                return self.reply(403, {"error": "La solicitud debe venir del tablero local."})
            if url.path == "/api/sync":
                return self.reply(200, local_account_metadata({"journal": journal_view(sync(runtime_config()))}))
            if url.path == "/api/notes":
                length = int(self.headers.get("Content-Length", 0))
                if not 1 <= length <= 32000 or self.headers.get_content_type() != "application/json":
                    raise ValueError("Solicitud de marcaje inválida.")
                return self.reply(200, update_notes(json.loads(self.rfile.read(length))))
        return self.reply(404, {"error": "Página no encontrada."})

    def safe_route(self):
        try:
            self.route()
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            self.reply(400, {"error": str(error) or "Solicitud inválida."})
        except (OSError, RuntimeError) as error:
            self.reply(503, {"error": str(error)})

    do_GET = safe_route
    do_POST = safe_route


class LocalServer(HTTPServer):
    allow_reuse_address = os.name != "nt"

    def __init__(self, address, handler, *, market, notify=True, ny_snapshot=None):
        super().__init__(address, handler)
        self.market = market
        self.notify = notify
        self.ny_snapshot = ny_snapshot
        self.started_at = SERVER_STARTED_AT
        self.draining = Event()

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def get_request(self):
        request, address = super().get_request()
        request.settimeout(10)
        return request, address

    def begin_shutdown(self):
        self.draining.set()
        if self.ny_snapshot:
            self.ny_snapshot.begin_shutdown()
        if self.market:
            self.market.begin_shutdown()

    def service_actions(self):
        if self.notify and not self.draining.is_set():
            OPENINGS.poll(datetime.now(timezone.utc))


def _source_revision():
    if SOURCE_REVISION_AT_START is not None:
        return SOURCE_REVISION_AT_START
    # Lazy import avoids coupling the dashboard to supervisor startup.
    from server_lifecycle import source_revision
    return source_revision(ROOT)


def _mt5_health():
    checked_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    try:
        settings = runtime_config()
        with connection(settings, blocking=False):
            result = {"connected": True, "state": "CONNECTED",
                      "checked_at_utc": checked_at, "error_type": None}
        if settings.get("state_scope"):
            result["account_mode"] = settings["trade_mode"]
        return result
    except MT5ConnectionBusyError:
        return {"connected": None, "state": "BUSY",
                "checked_at_utc": checked_at, "error_type": None}
    except (MT5ConnectionError, RuntimeError, OSError, ValueError) as exc:
        return {"connected": False, "state": "UNAVAILABLE",
                "checked_at_utc": checked_at, "error_type": type(exc).__name__}


def weekly_state():
    if os.environ.get("ICT3_WEEKEND_OVERRIDE") == "1" and weekend_period() is not None:
        return "WEEKEND_MANUAL_OVERRIDE"
    return "NORMAL"


def server_health(market=None):
    try:
        revision = _source_revision()
        revision_error = None
    except (OSError, RuntimeError, ImportError) as exc:
        revision = None
        revision_error = type(exc).__name__
    catalog_ok = isinstance(CATALOG, dict) and bool(CATALOG)
    engine = market.engine_status() if market else {"state": "UNAVAILABLE"}
    if engine["state"] in {"STALLED", "STOPPING"}:
        mt5 = {"connected": None, "state": "UNKNOWN", "checked_at_utc": None, "error_type": None}
    else:
        mt5 = _mt5_health()
    catalog_count = (len(CATALOG.get("forex", []))
                     + len(CATALOG.get("indices", {}))
                     + len(CATALOG.get("commodities", {}))) if catalog_ok else 0
    frontend_ready = all((ROOT / asset).is_file() for asset, _ in ASSETS.values())
    ready = mt5["connected"] and revision and frontend_ready and (not market or engine["state"] == "LIVE")
    return {
        "status": "HEALTHY" if ready else "DEGRADED",
        "mode": "OBSERVE_ONLY_NO_ORDER",
        "entry_authorized": False,
        "repository": str(ROOT.resolve()),
        "source_revision": revision,
        "revision_error_type": revision_error,
        "pid": os.getpid(),
        "instance_id": INSTANCE_ID,
        "engine": engine,
        "frontend_ready": frontend_ready,
        "weekly_state": weekly_state(),
        "started_at_utc": SERVER_STARTED_AT,
        "catalog": {"state": "CURRENT" if catalog_ok else "UNAVAILABLE",
                    "supported_count": catalog_count},
        "mt5": mt5,
        "mt5_connected": mt5["connected"],
        "checked_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def _managed_shutdown_reader(server):
    """Only the supervisor's inherited stdin may request graceful shutdown."""
    while True:
        line = sys.stdin.readline(512)
        if not line:
            # A supervisor crash closes the private control pipe; do not orphan
            # a worker that could outlive its owner and prevent a safe restart.
            break
        try:
            command = json.loads(line)
        except (json.JSONDecodeError, TypeError):
            continue
        if isinstance(command, dict) and command.get("action") == "STOP":
            break
    if isinstance(server, LocalServer):
        server.begin_shutdown()
    server.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SMC 3.0 · diario local de MT5")
    parser.add_argument("command", choices=("sync", "serve"))
    parser.add_argument("--managed", action="store_true",
                        help="acepta STOP solo por stdin heredado del supervisor")
    args = parser.parse_args()
    if args.command == "sync":
        journal = journal_view(sync(monitor_settings()))
        print(json.dumps({key: value for key, value in journal.items()
                          if key not in {"deals", "closed"}}, ensure_ascii=False, indent=2))
    else:
        if weekend_period() is not None and not (
            args.managed and os.environ.get("ICT3_WEEKEND_OVERRIDE") == "1"
        ):
            parser.exit(3, "ICT 3.0 está en descanso. Usa el acceso directo para abrirlo manualmente.\n")
        settings = monitor_settings()
        SOURCE_REVISION_AT_START = _source_revision()
        market = bind_runtime(settings)
        # A scoped/demonstration feed is for the local monitor only until a
        # separate publishing lineage has been reviewed and authorized.
        ny_snapshot = None if account_state(DATA, settings) else NewYorkSnapshotService()
        with (LocalServer(("127.0.0.1", PORT), Handler, market=market,
                          ny_snapshot=ny_snapshot) as server, market, (ny_snapshot or nullcontext())):
            print(f"SMC 3.0 en http://{LOCAL}", flush=True)
            if args.managed:
                serving = Thread(target=server.serve_forever,
                                 name="ict3-http-server", daemon=False)
                serving.start()
                control = Thread(target=_managed_shutdown_reader, args=(server,),
                                 name="ict3-supervisor-stdin", daemon=True)
                control.start()
                serving.join()
            else:
                server.serve_forever()
