import argparse
import csv
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from diario import DATA, ROOT, chart, config, journal_path, read_json, save_json, sync, workspace_key
from ict import SYMBOL, ict_chart
from poi_history import date_cutoff, scan_poi_history
from sesiones import OpeningMonitor
from motor_smc.instrumentos import CATALOG, SYMBOL_GROUPS
from motor_smc.servicio import MarketPanel
from motor_smc.avisos import MarketNotices

PORT = 8766
LOCAL = f"127.0.0.1:{PORT}"
MARKS = DATA / "marcajes.json"
OPENINGS = OpeningMonitor()
ASSETS = {"/": ("index.html", "text/html; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/multi_chart.js": ("multi_chart.js", "text/javascript; charset=utf-8"),
          "/style.css": ("style.css", "text/css; charset=utf-8")}
SENSITIVE_REQUESTS = {
    ("GET", "/api/journal"),
    ("GET", "/api/notes"),
    ("POST", "/api/sync"),
    ("POST", "/api/notes"),
}
TOKEN_APP_DIR = "SMC3.0"
TOKEN_FILENAME = "http-token"
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}\Z")


def system_tool(name):
    system_root = os.environ.get("SystemRoot")
    if not system_root:
        raise RuntimeError("SystemRoot no está disponible para asegurar el token local.")
    path = Path(system_root) / "System32" / name
    if not path.exists():
        raise RuntimeError(f"No se encontró la herramienta de Windows requerida: {name}")
    return str(path)


def local_token_path():
    appdata = os.environ.get("LOCALAPPDATA")
    if not appdata:
        raise RuntimeError("LOCALAPPDATA no está disponible para proteger el token local.")
    return Path(appdata) / TOKEN_APP_DIR / TOKEN_FILENAME


def _current_user_sid():
    completed = subprocess.run(
        [system_tool("whoami.exe"), "/user", "/fo", "csv", "/nh"],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise PermissionError("Windows no permitió identificar al usuario local.")
    try:
        row = next(csv.reader([completed.stdout.strip()]))
        sid = row[1]
    except (StopIteration, IndexError, csv.Error):
        raise PermissionError("Windows devolvió una identidad local inválida.") from None
    if not sid.upper().startswith("S-1-"):
        raise PermissionError("Windows devolvió un SID local inválido.")
    return sid


def _token_file_is_owner_only(path, expected_sid):
    completed = subprocess.run(
        [system_tool("icacls.exe"), str(path), "/findsid", f"*{expected_sid}", "/c"],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0 or str(path).lower() not in completed.stdout.lower():
        raise PermissionError("No se pudieron inspeccionar los permisos del token local.")
    completed = subprocess.run(
        [system_tool("icacls.exe"), str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise PermissionError("No se pudieron inspeccionar los permisos del token local.")
    permissions = [line.strip() for line in completed.stdout.splitlines()
                   if ":(" in line]
    if len(permissions) != 1 or not permissions[0].endswith(":(F)"):
        raise PermissionError("El token local debe ser accesible únicamente por su propietario.")
    return True


def _protect_token_file(path):
    sid = _current_user_sid()
    completed = subprocess.run(
        [system_tool("icacls.exe"), str(path), "/inheritance:r", "/grant:r",
         f"*{sid}:(F)"],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise PermissionError("Windows no permitió proteger el token local.")
    if not _token_file_is_owner_only(path, sid):
        raise PermissionError("Los permisos del token local no son seguros.")


def _new_token(path):
    token = secrets.token_urlsafe(32)
    path.write_text(token, encoding="ascii")
    return token


def load_local_token(path=None):
    path = Path(path) if path is not None else local_token_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.is_symlink():
        raise PermissionError("El archivo del token local no puede ser un enlace.")
    if not path.exists():
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(descriptor)
    _protect_token_file(path)
    try:
        token = path.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        raise RuntimeError("No se pudo leer el token local protegido.") from None
    if not TOKEN_PATTERN.fullmatch(token):
        token = _new_token(path)
        _protect_token_file(path)
    return token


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
        if status == 401:
            self.send_header("WWW-Authenticate", "Bearer")
        self.end_headers()
        self.wfile.write(encoded)

    def authorized(self):
        expected = getattr(self.server, "auth_token", None)
        values = self.headers.get_all("Authorization", [])
        if not expected or len(values) != 1:
            return False
        value = values[0]
        if not value.startswith("Bearer "):
            return False
        supplied = value[7:]
        return TOKEN_PATTERN.fullmatch(supplied) is not None and hmac.compare_digest(
            supplied, expected)

    def route(self):
        if self.headers.get("Host") != LOCAL:
            return self.reply(403, {"error": "Usa la dirección local del proyecto."})
        url = urlsplit(self.path)
        if (self.command, url.path) in SENSITIVE_REQUESTS and not self.authorized():
            return self.reply(401, {"error": "Falta autorización para esta operación local."})
        if self.command == "GET":
            if url.path in ASSETS:
                file, mime = ASSETS[url.path]
                return self.reply(200, (ROOT / file).read_bytes(), mime)
            if url.path == "/api/market":
                query = parse_qs(url.query)
                symbol = query.get("symbol", [""])[0]
                frame = query.get("tf", [""])[0]
                return self.reply(200, self.server.market.read(symbol, frame))
            if url.path == "/api/market-universe":
                return self.reply(200, self.server.market.universe())
            if url.path == "/api/watchlist":
                return self.reply(200, self.server.market.watchlist())
            if url.path in {"/api/chart", "/api/ict"}:
                query = parse_qs(url.query)
                symbol = query.get("symbol", [""])[0]
                frame = query.get("tf", [""])[0]
                if url.path == "/api/chart":
                    return self.reply(200, chart(config(), symbol, frame))
                cutoff = int(query["at"][0]) if "at" in query else None
                if cutoff is not None and not 0 < cutoff < 4102444800:
                    raise ValueError("Corte de revisión inválido.")
                return self.reply(200, ict_chart(config(), symbol, frame, cutoff))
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
                return self.reply(200, scan_poi_history(config(), symbols, cutoff, summary=summary))
            if url.path == "/api/journal":
                return self.reply(200, {"journal": read_json(journal_path(config()))})
            if url.path == "/api/openings":
                symbol = parse_qs(url.query).get("symbol", [SYMBOL])[0]
                return self.reply(200, OPENINGS.read(datetime.now(timezone.utc), symbol))
            if url.path == "/api/notes":
                return self.reply(200, read_json(MARKS, {}))
        elif self.command == "POST":
            if self.headers.get("Origin") != f"http://{LOCAL}":
                return self.reply(403, {"error": "La solicitud debe venir del tablero local."})
            if url.path == "/api/sync":
                return self.reply(200, {"journal": sync(config())})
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
    def __init__(self, address, handler, *, market, notify=True, auth_token=None):
        super().__init__(address, handler)
        self.market = market
        self.notify = notify
        self.auth_token = auth_token

    def service_actions(self):
        if self.notify:
            OPENINGS.poll(datetime.now(timezone.utc))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SMC 3.0 · diario local de MT5")
    parser.add_argument("command", choices=("sync", "serve"))
    args = parser.parse_args()
    if args.command == "sync":
        journal = sync(config())
        print(json.dumps({key: value for key, value in journal.items()
                          if key not in {"deals", "closed"}}, ensure_ascii=False, indent=2))
    else:
        auth_token = load_local_token()
        market = MarketPanel(notices=MarketNotices())
        with LocalServer(("127.0.0.1", PORT), Handler, market=market,
                         auth_token=auth_token) as server, market:
            print(f"SMC 3.0 en http://{LOCAL}", flush=True)
            print(f"Token local protegido: {local_token_path()}", flush=True)
            server.serve_forever()
