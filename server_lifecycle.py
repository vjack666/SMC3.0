"""Per-user authenticated supervisor for the local ICT 3.0 server.

The supervisor owns one worker through private stdin/stdout pipes. Fixed
lifecycle operations use a Windows named pipe with a current-user SID DACL and
an HMAC key in an ACL-protected directory. HTTP remains read-only for control.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import csv
import ctypes
from ctypes import wintypes
import hashlib
import hmac
import importlib.util
import json
import os
from pathlib import Path
import queue
import re
import secrets
import socket
import struct
import subprocess
import sys
import threading
import time
import traceback
from datetime import datetime, timezone
import uuid
import zipfile
from urllib.error import URLError
from urllib.request import urlopen

from ict3_weekend import weekend_period

ROOT = Path(__file__).resolve().parent
PORT = 8766
HOST = "127.0.0.1"
PRIVATE_RELATIVE = Path("runtime") / "ict3-server-lifecycle"
LEGACY_PRIVATE_RELATIVE = Path("data") / "server-lifecycle"


def private_directory(root: Path = ROOT) -> Path:
    """Return the isolated, ignored runtime directory for supervisor state."""
    return root / PRIVATE_RELATIVE


def legacy_private_directory(root: Path = ROOT) -> Path:
    """Return the pre-migration directory for read-only compatibility."""
    return root / LEGACY_PRIVATE_RELATIVE


PRIVATE = private_directory(ROOT)
KEY_FILE = PRIVATE / "control.key"
STATUS_FILE = PRIVATE / "status.json"
LOG_FILE = PRIVATE / "supervisor.log"
BACKUPS = PRIVATE / "backups"
MAX_FRAME = 65536
STOP_TIMEOUT = 20
HEALTH_TIMEOUT = 45
POLL_SECONDS = 0.5
MAX_RESTARTS = 3
RESTART_WINDOW_SECONDS = 600
STABLE_UPTIME_SECONDS = 300
HEALTH_POLL_SECONDS = 5
HEALTH_FAILURE_GRACE_SECONDS = 15
HEALTH_RESTART_REASON = "WORKER_HEALTH_UNRECOVERABLE"
WEEKEND_SHUTDOWN = "WEEKEND_SCHEDULED_SHUTDOWN"
WEEKEND_OVERRIDE = "WEEKEND_MANUAL_OVERRIDE"
ALLOWED = frozenset({"START", "STOP", "RESTART", "STATUS", "HEALTH", "RELOAD",
                     "OPEN-APP", "RECONCILE-WEEKEND", "RECOVER-ONCE"})
RELOAD_TESTS = (
    "test_server_lifecycle.py",
    "test_server_health.py",
    "test_desktop_launcher.py",
    "test_ict3_weekend_drain.py",
    "test_market_notices.py",
    "test_motor_smc.py",
)

PIPE_ACCESS_DUPLEX = 0x00000003
PIPE_TYPE_BYTE = 0x00000000
PIPE_READMODE_BYTE = 0x00000000
PIPE_WAIT = 0x00000000
PIPE_UNLIMITED_INSTANCES = 255
GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
OPEN_EXISTING = 3
SDDL_REVISION_1 = 1
ERROR_PIPE_CONNECTED = 535
ERROR_ALREADY_EXISTS = 183
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _process_creation_utc(process_handle) -> str | None:
    """Read the OS creation FILETIME from a process handle without PID lookup."""
    if os.name != "nt" or not process_handle:
        return None

    class FILETIME(ctypes.Structure):
        _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]

    created, exited, kernel, user = FILETIME(), FILETIME(), FILETIME(), FILETIME()
    query = ctypes.windll.kernel32.GetProcessTimes
    query.argtypes = [wintypes.HANDLE, ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME),
                      ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME)]
    query.restype = wintypes.BOOL
    raw_handle = getattr(process_handle, "_handle", process_handle)
    if not query(wintypes.HANDLE(raw_handle), ctypes.byref(created), ctypes.byref(exited),
                 ctypes.byref(kernel), ctypes.byref(user)):
        raise ctypes.WinError()
    ticks = (created.dwHighDateTime << 32) | created.dwLowDateTime
    unix_seconds = ticks / 10_000_000 - 11_644_473_600
    return datetime.fromtimestamp(unix_seconds, timezone.utc).isoformat().replace("+00:00", "Z")


def source_revision(root: Path = ROOT) -> str:
    """Fingerprint application sources, including local uncommitted changes."""
    paths = _application_sources(root)
    digest = hashlib.sha256()
    for path in sorted(set(paths), key=lambda item: item.relative_to(root).as_posix()):
        if not path.is_file():
            continue
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return "sha256:" + digest.hexdigest()


def _application_sources(root: Path) -> list[Path]:
    paths = [path for path in root.glob("*.py") if not path.name.startswith("test_")]
    paths.extend(root / name for name in ("index.html", "app.js", "style.css", "abrir-smc.cmd")
                 if (root / name).is_file())
    module_dir = root / "motor_smc"
    if module_dir.is_dir():
        paths.extend(path for path in module_dir.glob("*.py") if path.is_file())
    tools_dir = root / "tools"
    if tools_dir.is_dir():
        paths.extend(path for pattern in ("*.py", "*.pyw", "*.ps1", "*.cmd")
                     for path in tools_dir.glob(pattern) if path.is_file())
    return paths


def archive_source_set(root: Path = ROOT) -> dict:
    """Archive the current app source set for rollback; never include data or tests."""
    root = root.resolve()
    paths = _application_sources(root)
    revision = source_revision(root)
    releases = private_directory(root) / "releases"
    release = releases / (revision.removeprefix("sha256:") + ".zip")
    if release.is_file():
        manifest = _release_manifest(release)
        if manifest.get("source_revision") == revision:
            return {"path": str(release), "source_revision": revision}
        raise RuntimeError("Hay una colisión o manifiesto inválido en el archivo de versiones.")
    releases.mkdir(parents=True, exist_ok=True)
    staging = releases / (".pending-" + uuid.uuid4().hex + ".zip")
    files = []
    try:
        with zipfile.ZipFile(staging, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for source in paths:
                relative = source.relative_to(root).as_posix()
                raw = source.read_bytes()
                archive.writestr(relative, raw)
                files.append({"path": relative, "bytes": len(raw),
                              "sha256": hashlib.sha256(raw).hexdigest()})
            manifest = {"schema_version": "ict3.source-release/1.0",
                        "created_at_utc": utc_now(), "source_revision": revision,
                        "files": files}
            archive.writestr("manifest.json",
                             json.dumps(manifest, ensure_ascii=False, sort_keys=True,
                                        indent=2).encode("utf-8") + b"\n")
        staging.replace(release)
    except Exception:
        staging.unlink(missing_ok=True)
        raise
    return {"path": str(release), "source_revision": revision}


def _release_manifest(release_path: Path) -> dict:
    with zipfile.ZipFile(release_path, "r") as archive:
        if archive.namelist().count("manifest.json") != 1:
            raise ValueError("El release debe contener exactamente un manifiesto.")
        return json.loads(archive.read("manifest.json").decode("utf-8"))


def restore_source_set(root: Path, release_path: Path, expected_revision: str) -> None:
    """Restore archived application files atomically after validating the entire release."""
    root, release_path = root.resolve(), release_path.resolve()
    if release_path.parent != (private_directory(root) / "releases").resolve():
        raise ValueError("El archivo de rollback debe estar dentro de releases del proyecto.")
    with zipfile.ZipFile(release_path, "r") as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or names.count("manifest.json") != 1:
            raise ValueError("El release tiene rutas duplicadas o manifiesto inválido.")
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
        if (manifest.get("schema_version") != "ict3.source-release/1.0"
                or manifest.get("source_revision") != expected_revision
                or not isinstance(manifest.get("files"), list)):
            raise ValueError("El manifiesto del release no coincide con la revisión esperada.")
        validated = []
        seen = set()
        for item in manifest["files"]:
            relative = item.get("path")
            if not isinstance(relative, str) or relative in seen:
                raise ValueError("Ruta duplicada o inválida en el release.")
            path = Path(relative)
            allowed_root = {
                "index.html", "app.js", "style.css", "abrir-smc.cmd",
            }
            allowed_group = (len(path.parts) == 1 and (path.suffix == ".py"
                                                       and not path.name.startswith("test_")
                                                       or path.name in allowed_root))
            allowed_tree = (len(path.parts) == 2 and path.parts[0] in {"motor_smc", "tools"}
                            and path.suffix.lower() in {".py", ".pyw", ".ps1", ".cmd"}
                            and not path.name.startswith("test_"))
            if (path.is_absolute() or ".." in path.parts
                    or path.drive or "\\" in relative or ":" in relative
                    or not (allowed_group or allowed_tree) or relative not in names):
                raise ValueError("El release contiene una ruta fuera del conjunto de código permitido.")
            raw = archive.read(relative)
            if (len(raw) != item.get("bytes")
                    or hashlib.sha256(raw).hexdigest() != item.get("sha256")):
                raise ValueError("Falló la verificación SHA-256 del release.")
            seen.add(relative)
            validated.append((root / path, raw))
        if set(names) != seen | {"manifest.json"}:
            raise ValueError("El release contiene archivos no declarados.")
    if not validated:
        raise ValueError("El release no contiene fuentes para restaurar.")
    for destination, raw in validated:
        destination.parent.mkdir(parents=True, exist_ok=True)
        staging = destination.with_name(destination.name + ".rollback-" + uuid.uuid4().hex)
        try:
            staging.write_bytes(raw)
            staging.replace(destination)
        finally:
            staging.unlink(missing_ok=True)
    if source_revision(root) != expected_revision:
        raise RuntimeError("La revisión restaurada no coincide con su fingerprint.")


def pipe_name(root: Path = ROOT) -> str:
    identity = hashlib.sha256(str(root.resolve()).casefold().encode("utf-8")).hexdigest()[:20]
    return rf"\\.\pipe\ICT3-Lifecycle-{identity}-v1"


def named_pipe_sddl(sid: str) -> str:
    if not isinstance(sid, str) or not sid.startswith("S-1-"):
        raise ValueError("SID Windows inválido.")
    return f"D:P(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;{sid})"


def record_crash(crash_times: list[float], now: float, uptime_seconds: float) -> tuple[list[float], bool]:
    """Track failures in a rolling window and reset only after stable uptime."""
    recent = [] if uptime_seconds >= STABLE_UPTIME_SECONDS else [
        stamp for stamp in crash_times if now - stamp <= RESTART_WINDOW_SECONDS
    ]
    recent.append(now)
    return recent, len(recent) >= MAX_RESTARTS


def signed_request(action: str, key: bytes, *, now: int | None = None,
                   nonce: str | None = None) -> bytes:
    action = action.upper()
    if action not in ALLOWED:
        raise ValueError("Operación de ciclo de vida no permitida.")
    body = {"action": action, "issued_at": int(time.time()) if now is None else int(now),
            "nonce": nonce or secrets.token_hex(16)}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    envelope = {**body, "signature": hmac.new(key, canonical, hashlib.sha256).hexdigest()}
    return json.dumps(envelope, separators=(",", ":")).encode("utf-8")


def verify_request(raw: bytes, key: bytes, used_nonces: set[str], *,
                   now: int | None = None) -> str:
    value = json.loads(raw.decode("utf-8"))
    if not isinstance(value, dict) or value.get("action") not in ALLOWED:
        raise ValueError("Operación de ciclo de vida no permitida.")
    issued_at, nonce, signature = value.get("issued_at"), value.get("nonce"), value.get("signature")
    current = int(time.time()) if now is None else int(now)
    if (type(issued_at) is not int or abs(current - issued_at) > 30
            or not isinstance(nonce, str) or len(nonce) != 32
            or nonce in used_nonces or not isinstance(signature, str)):
        raise ValueError("La solicitud expiró o ya fue procesada.")
    body = {"action": value["action"], "issued_at": issued_at, "nonce": nonce}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    expected = hmac.new(key, canonical, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        raise PermissionError("Autenticación IPC inválida.")
    used_nonces.add(nonce)
    return value["action"]


def _current_user_sid() -> str:
    if os.name != "nt":
        raise RuntimeError("El supervisor requiere Windows.")
    result = subprocess.run(["whoami.exe", "/user", "/fo", "csv", "/nh"],
                            capture_output=True, text=True, timeout=10, check=True,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    if not lines:
        raise RuntimeError("No se pudo resolver el SID actual.")
    fields = next(csv.reader([lines[0]]))
    sid = fields[1].strip() if len(fields) > 1 else ""
    if not sid.startswith("S-1-"):
        raise RuntimeError("No se pudo resolver el SID actual.")
    return sid


def _private_acl_from_sddl(sddl: str, sid: str, *, directory: bool) -> bool:
    """Recognize only the private ACL installed by ICT 3.0, including trusted owners."""
    trusted = {sid, "SY", "BA"}
    match = re.fullmatch(r"O:([^G]+)(?:G:[^D]+)?D:([A-Z]*)((?:\([^()]+\))+)", sddl)
    if not match:
        return False
    owner, flags, entries = match.groups()
    expected_flags = {"OICI"} if directory else {"", "ID"}
    if owner not in trusted or (directory and "P" not in flags):
        return False
    principals = set()
    for fields in re.findall(r"\(([^()]+)\)", entries):
        items = fields.split(";")
        if (len(items) != 6 or items[0] != "A" or items[1] not in expected_flags
                or items[2] != "FA" or items[3:5] != ["", ""] or items[5] not in trusted):
            return False
        principals.add(items[5])
    return principals == trusted


def _private_acl_is_safe(path: Path, sid: str, *, directory: bool) -> bool:
    if os.name != "nt":
        return False
    advapi = ctypes.windll.advapi32
    read = advapi.GetFileSecurityW
    read.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.LPVOID,
                     wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    read.restype = wintypes.BOOL
    convert = advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW
    convert.argtypes = [wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
                        ctypes.POINTER(wintypes.LPWSTR), wintypes.LPVOID]
    convert.restype = wintypes.BOOL
    size = wintypes.DWORD()
    owner_and_dacl = 5
    read(str(path), owner_and_dacl, None, 0, ctypes.byref(size))
    if not size.value:
        return False
    security = ctypes.create_string_buffer(size.value)
    output = wintypes.LPWSTR()
    if not read(str(path), owner_and_dacl, security, size.value, ctypes.byref(size)):
        return False
    if not convert(security, SDDL_REVISION_1, owner_and_dacl, ctypes.byref(output), None):
        return False
    release = ctypes.windll.kernel32.LocalFree
    release.argtypes = [wintypes.HANDLE]
    release.restype = wintypes.HANDLE
    try:
        return _private_acl_from_sddl(output.value or "", sid, directory=directory)
    finally:
        release(ctypes.cast(output, wintypes.HANDLE))


def _apply_private_acl(path: Path, sid: str, *, directory: bool) -> None:
    if _private_acl_is_safe(path, sid, directory=directory):
        return
    grants = (f"*{sid}:(OI)(CI)F", "*S-1-5-18:(OI)(CI)F", "*S-1-5-32-544:(OI)(CI)F") \
        if directory else (f"*{sid}:F", "*S-1-5-18:F", "*S-1-5-32-544:F")
    command = ["icacls.exe", str(path), "/inheritance:r", "/grant:r", *grants]
    # Secure this directory and its future descendants by inheritance. Never
    # rewrite ACLs of historical backup contents during a normal boot.
    result = subprocess.run(command, capture_output=True, text=True, timeout=30,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode:
        raise PermissionError(f"No se pudo restringir la ACL de {path}: "
                              + (result.stderr.strip() or result.stdout.strip()))
    if not _private_acl_is_safe(path, sid, directory=directory):
        raise PermissionError(f"La ACL de {path} incluye permisos inesperados.")


def _secure_private_directory(root: Path = ROOT) -> Path:
    directory = private_directory(root)
    directory.mkdir(parents=True, exist_ok=True)
    sid = _current_user_sid()
    _apply_private_acl(directory, sid, directory=True)
    return directory


def _ensure_key(root: Path = ROOT) -> bytes:
    directory = _secure_private_directory(root)
    path = directory / "control.key"
    legacy_path = legacy_private_directory(root) / "control.key"
    if not path.exists():
        # Reuse the existing protected key when migrating from the previous
        # supervisor. This preserves IPC with a live instance and leaves all
        # historical files and ACLs untouched.
        if legacy_path.is_file():
            if os.name == "nt" and not _private_acl_is_safe(
                    legacy_path, _current_user_sid(), directory=False):
                raise PermissionError("La ACL de la clave IPC heredada no es segura.")
            key = legacy_path.read_bytes()
            if len(key) != 32:
                raise RuntimeError("La clave IPC local tiene longitud inválida.")
            return key
        try:
            with path.open("xb") as handle:
                handle.write(secrets.token_bytes(32))
                handle.flush()
                os.fsync(handle.fileno())
        except FileExistsError:
            pass
    _apply_private_acl(path, _current_user_sid(), directory=False)
    key = path.read_bytes()
    if len(key) != 32:
        raise RuntimeError("La clave IPC local tiene longitud inválida.")
    return key


def _load_key(root: Path = ROOT) -> bytes:
    path = private_directory(root) / "control.key"
    if not path.is_file():
        path = legacy_private_directory(root) / "control.key"
    key = path.read_bytes()
    if len(key) != 32:
        raise RuntimeError("La clave IPC local tiene longitud inválida.")
    return key


def _atomic_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    staging = path.with_name(path.name + ".pending-" + uuid.uuid4().hex)
    try:
        staging.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                           encoding="utf-8")
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)


def _append_log(path: Path, event: str, **details) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = {"at_utc": utc_now(), "event": event, **details}
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")


def snapshot_state(root: Path = ROOT) -> dict:
    """Create a read-only backup of non-secret state before controlled restart."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    target_dir = private_directory(root) / "backups" / stamp
    target_dir.mkdir(parents=True, exist_ok=False)
    names = ("ict3-monitor-state.json", "avisos-motor.json", "avisos-apertura.json",
             "marcajes.json")
    files = []
    data = root / "data"
    sources = [data / name for name in names]
    sources.extend(path for name in names for path in (data / "by-account").glob(f"*/{name}"))
    for source in sources:
        if not source.is_file():
            continue
        raw = source.read_bytes()
        backup_path = target_dir / source.relative_to(data)
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        backup_path.write_bytes(raw)
        files.append({"path": source.relative_to(root).as_posix(), "bytes": len(raw),
                      "sha256": hashlib.sha256(raw).hexdigest()})
    graph = root / "graphify-out" / "graph.json"
    if graph.is_file():
        raw = graph.read_bytes()
        (target_dir / "graph.json").write_bytes(raw)
        files.append({"path": "graphify-out/graph.json", "bytes": len(raw),
                      "sha256": hashlib.sha256(raw).hexdigest()})
    manifest = {"schema_version": "ict3.lifecycle-state-backup/1.0",
                "created_at_utc": utc_now(), "repository": str(root.resolve()),
                "files": files, "automatic_restore": False}
    _atomic_json(target_dir / "manifest.json", manifest)
    return {"path": str(target_dir), "files": len(files),
            "manifest_sha256": hashlib.sha256((target_dir / "manifest.json").read_bytes()).hexdigest()}


def _check_environment(root: Path = ROOT) -> None:
    expected = {
        (root / ".venv" / "Scripts" / "python.exe").resolve(),
        (root / ".venv" / "Scripts" / "pythonw.exe").resolve(),
    }
    actual = Path(sys.executable).resolve()
    if os.name == "nt" and str(actual).casefold() not in {
            str(path).casefold() for path in expected}:
        raise RuntimeError("Ejecuta el supervisor con Python/Pythonw del .venv del repositorio.")
    for module in ("MetaTrader5", "pandas"):
        if importlib.util.find_spec(module) is None:
            raise RuntimeError(f"Falta la dependencia {module} en el entorno del proyecto.")
    from diario import account_config_path

    if not account_config_path(root).is_file():
        raise RuntimeError("Falta el archivo de cuenta ICT3; no se generará ni modificará configuración.")


def _health(timeout: float = 2.0) -> dict | None:
    try:
        with urlopen(f"http://{HOST}:{PORT}/api/health", timeout=timeout) as response:
            value = json.loads(response.read(MAX_FRAME).decode("utf-8"))
        return value if isinstance(value, dict) else None
    except (OSError, URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError):
        return None


def _inspect_process(pid: int) -> dict:
    """Read identity only; this function never sends a process-control signal."""
    if os.name != "nt" or type(pid) is not int or pid <= 0:
        return {"state": "UNKNOWN", "reason": "process_query_unavailable"}
    open_process = ctypes.windll.kernel32.OpenProcess
    open_process.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    open_process.restype = wintypes.HANDLE
    handle = open_process(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        error = ctypes.windll.kernel32.GetLastError()
        if error in (87, 1168):
            return {"state": "DEAD", "reason": "process_not_found"}
        return {"state": "UNKNOWN", "reason": "process_query_denied", "winerror": error}
    try:
        image_buffer = ctypes.create_unicode_buffer(32768)
        image_length = wintypes.DWORD(len(image_buffer))
        query_image = ctypes.windll.kernel32.QueryFullProcessImageNameW
        query_image.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                ctypes.POINTER(wintypes.DWORD)]
        query_image.restype = wintypes.BOOL
        if not query_image(handle, 0, image_buffer, ctypes.byref(image_length)):
            return {"state": "UNKNOWN", "reason": "process_image_query_failed",
                    "winerror": ctypes.windll.kernel32.GetLastError()}
        return {"state": "PRESENT", "executable": image_buffer.value,
                "created_at_utc": _process_creation_utc(handle)}
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


def offline_status(root: Path = ROOT, *, inspector=None, health_reader=None,
                   port_checker=None) -> dict:
    """Return read-only status if no authenticated supervisor is reachable."""
    root = root.resolve()
    status_paths = (private_directory(root) / "status.json",
                    legacy_private_directory(root) / "status.json")
    stored = None
    for status_path in status_paths:
        try:
            stored = json.loads(status_path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            continue
        if isinstance(stored, dict):
            break
    inspect = inspector or _inspect_process
    health = (health_reader or _health)()
    port_open = (port_checker or _port_open)()
    weekly_state = WEEKEND_SHUTDOWN if weekend_period() is not None else "NORMAL"
    if not isinstance(stored, dict):
        return {"ok": False, "state": "SUPERVISOR_OFFLINE",
                "worker_identity_state": "UNKNOWN" if port_open else "NO_STATUS_RECORD",
                "supervisor_identity_state": "UNKNOWN",
                "port_8766_open": port_open, "http_health": health,
                "repository": str(root), "weekly_state": weekly_state}
    supervisor_state = "NO_SUPERVISOR_PID"
    supervisor_pid = stored.get("supervisor_pid")
    if type(supervisor_pid) is int:
        supervisor_identity = inspect(supervisor_pid)
        if supervisor_identity.get("state") == "DEAD":
            supervisor_state = "STALE_RECORD"
        elif supervisor_identity.get("state") != "PRESENT":
            supervisor_state = "UNKNOWN"
        elif (str(supervisor_identity.get("executable", "")).casefold()
              != str(stored.get("supervisor_executable", "")).casefold()
              or supervisor_identity.get("created_at_utc")
              != stored.get("supervisor_process_created_at_utc")):
            supervisor_state = "PID_IDENTITY_MISMATCH"
        else:
            supervisor_state = "PRESENT_BUT_PIPE_UNREACHABLE"
    if stored.get("repository") != str(root):
        worker_state = "UNKNOWN"
    else:
        pid = stored.get("worker_pid")
        if type(pid) is not int:
            worker_state = "NO_OWNED_WORKER"
        else:
            identity = inspect(pid)
            if identity.get("state") == "DEAD":
                worker_state = "STALE_RECORD"
            elif identity.get("state") != "PRESENT":
                worker_state = "UNKNOWN"
            elif (str(identity.get("executable", "")).casefold()
                  != str(stored.get("worker_executable", "")).casefold()
                  or identity.get("created_at_utc")
                  != stored.get("worker_process_created_at_utc")):
                worker_state = "PID_IDENTITY_MISMATCH"
            else:
                worker_state = "PRESENT_UNSUPERVISED"
    result = {"ok": False, "state": "SUPERVISOR_OFFLINE",
              "supervisor_identity_state": supervisor_state,
              "worker_identity_state": worker_state, "port_8766_open": port_open,
              "http_health": health, "stored_status": stored,
              "repository": str(root), "weekly_state": weekly_state,
              "last_shutdown_reason": stored.get("last_shutdown_reason")}
    return result


def _listener_pid(host: str = HOST, port: int = PORT) -> int | None:
    """Read the Windows IPv4 listener owner from the TCP table."""
    if os.name != "nt":
        return None
    table = ctypes.windll.iphlpapi.GetExtendedTcpTable
    table.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD),
                      wintypes.BOOL, wintypes.ULONG, wintypes.DWORD, wintypes.ULONG]
    table.restype = wintypes.DWORD
    size = wintypes.DWORD()
    # TCP_TABLE_OWNER_PID_LISTENER = 3. Retry if the table grows while reading it.
    buffer = None
    for _ in range(3):
        result = table(buffer, ctypes.byref(size), False, socket.AF_INET, 3, 0)
        if result == 0:
            break
        if result != 122 or not size.value:  # ERROR_INSUFFICIENT_BUFFER
            raise OSError(result, "No se pudo verificar el propietario TCP de ICT 3.0")
        buffer = ctypes.create_string_buffer(size.value)
    if result or buffer is None:
        raise RuntimeError("La tabla TCP cambió durante la verificación de ICT 3.0.")
    rows = struct.Struct("=6I")
    address = struct.unpack("=I", socket.inet_aton(host))[0]
    count = struct.unpack_from("=I", buffer)[0]
    owners = {owner for _, local_address, local_port, _, _, owner
              in rows.iter_unpack(buffer.raw[4:4 + count * rows.size])
              if local_address == address and socket.ntohs(local_port & 0xFFFF) == port}
    return owners.pop() if len(owners) == 1 else None


class _ProcessEntry(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("usage", wintypes.DWORD),
                ("pid", wintypes.DWORD), ("heap_id", ctypes.c_size_t),
                ("module_id", wintypes.DWORD), ("threads", wintypes.DWORD),
                ("parent_pid", wintypes.DWORD), ("priority", wintypes.LONG),
                ("flags", wintypes.DWORD), ("filename", wintypes.WCHAR * 260)]


def _is_worker_process(pid: int, worker_pid: int) -> bool:
    if pid == worker_pid:
        return True
    if os.name != "nt":
        return False
    kernel = ctypes.windll.kernel32
    snapshot = kernel.CreateToolhelp32Snapshot
    snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    snapshot.restype = wintypes.HANDLE
    first, next_process = kernel.Process32FirstW, kernel.Process32NextW
    for reader in (first, next_process):
        reader.argtypes = [wintypes.HANDLE, ctypes.POINTER(_ProcessEntry)]
        reader.restype = wintypes.BOOL
    handle = snapshot(0x00000002, 0)  # TH32CS_SNAPPROCESS
    if handle == INVALID_HANDLE_VALUE:
        raise ctypes.WinError()
    try:
        entry = _ProcessEntry()
        entry.size = ctypes.sizeof(entry)
        available = first(handle, ctypes.byref(entry))
        while available:
            if entry.pid == pid:
                # The Windows venv launcher may own a direct base-python child.
                return entry.parent_pid == worker_pid
            available = next_process(handle, ctypes.byref(entry))
        return False
    finally:
        kernel.CloseHandle(handle)


def _managed_health_ready(health: dict | None, revision: str, root: Path,
                          pid: int, instance_id: str) -> bool:
    http_pid = health.get("pid") if health else None
    return bool(
        health and instance_id and type(http_pid) is int
        and health.get("instance_id") == instance_id
        and health.get("source_revision") == revision
        and health.get("repository") == str(root.resolve())
        and health.get("mode") == "OBSERVE_ONLY_NO_ORDER"
        and health.get("entry_authorized") is False
        and health.get("status") == "HEALTHY"
        and health.get("mt5_connected") is True
        and health.get("frontend_ready") is True
        and isinstance(health.get("engine"), dict)
        and health["engine"].get("state") == "LIVE"
        and _listener_pid() == http_pid and _is_worker_process(http_pid, pid))


def _wait_health(revision: str, root: Path, pid: int, instance_id: str,
                 timeout: float = HEALTH_TIMEOUT) -> dict:
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        last = _health()
        if _managed_health_ready(last, revision, root, pid, instance_id):
            return last
        time.sleep(POLL_SECONDS)
    raise RuntimeError(f"El servidor no confirmó la revisión segura esperada: {last!r}")


def _port_open() -> bool:
    if os.name == "nt" and (_listener_pid(HOST, PORT) or _listener_pid("0.0.0.0", PORT)):
        return True
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.25)
        return sock.connect_ex((HOST, PORT)) == 0


class _SecurityAttributes(ctypes.Structure):
    _fields_ = [("nLength", wintypes.DWORD), ("lpSecurityDescriptor", wintypes.LPVOID),
                ("bInheritHandle", wintypes.BOOL)]


def _make_pipe(name: str, sid: str):
    descriptor = wintypes.LPVOID()
    convert = ctypes.windll.advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW
    convert.argtypes = [wintypes.LPCWSTR, wintypes.DWORD,
                        ctypes.POINTER(wintypes.LPVOID), ctypes.POINTER(wintypes.DWORD)]
    convert.restype = wintypes.BOOL
    if not convert(named_pipe_sddl(sid), SDDL_REVISION_1, ctypes.byref(descriptor), None):
        raise ctypes.WinError()
    attrs = _SecurityAttributes(ctypes.sizeof(_SecurityAttributes), descriptor, False)
    create = ctypes.windll.kernel32.CreateNamedPipeW
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                       wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                       ctypes.POINTER(_SecurityAttributes)]
    create.restype = wintypes.HANDLE
    handle = create(name, PIPE_ACCESS_DUPLEX, PIPE_TYPE_BYTE | PIPE_READMODE_BYTE | PIPE_WAIT,
                    PIPE_UNLIMITED_INSTANCES, MAX_FRAME, MAX_FRAME, 1000, ctypes.byref(attrs))
    ctypes.windll.kernel32.LocalFree(descriptor)
    if handle == INVALID_HANDLE_VALUE:
        raise ctypes.WinError()
    return handle


def _read_exact(handle, length: int, *, deadline: float | None = None) -> bytes:
    read_file = ctypes.windll.kernel32.ReadFile
    read_file.argtypes = [wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD,
                          ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
    read_file.restype = wintypes.BOOL
    output = bytearray()
    while len(output) < length:
        size = min(length - len(output), 8192)
        if deadline is not None:
            peek = ctypes.windll.kernel32.PeekNamedPipe
            peek.argtypes = [wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD,
                             wintypes.LPVOID, ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
            peek.restype = wintypes.BOOL
            available = wintypes.DWORD()
            while not available.value:
                if time.monotonic() >= deadline:
                    raise TimeoutError("El supervisor no respondió dentro del plazo del canal IPC.")
                if not peek(handle, None, 0, None, ctypes.byref(available), None):
                    raise ctypes.WinError()
                if not available.value:
                    time.sleep(0.05)
            size = min(size, available.value)
        buffer = ctypes.create_string_buffer(size)
        count = wintypes.DWORD()
        if not read_file(handle, buffer, size, ctypes.byref(count), None):
            raise ctypes.WinError()
        if count.value == 0:
            raise ConnectionError("El cliente cerró el canal IPC.")
        output.extend(buffer.raw[:count.value])
    return bytes(output)


def _read_frame(handle, *, deadline: float | None = None) -> bytes:
    length = int.from_bytes(_read_exact(handle, 4, deadline=deadline), "big")
    if not 1 <= length <= MAX_FRAME:
        raise ValueError("Tamaño de mensaje IPC inválido.")
    return _read_exact(handle, length, deadline=deadline)


def _write_frame(handle, payload: bytes) -> None:
    write_file = ctypes.windll.kernel32.WriteFile
    write_file.argtypes = [wintypes.HANDLE, wintypes.LPCVOID, wintypes.DWORD,
                           ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
    write_file.restype = wintypes.BOOL
    if len(payload) > MAX_FRAME:
        raise ValueError("Respuesta IPC demasiado grande.")
    frame = len(payload).to_bytes(4, "big") + payload
    offset = 0
    while offset < len(frame):
        chunk = frame[offset:offset + 8192]
        buffer = ctypes.create_string_buffer(chunk)
        count = wintypes.DWORD()
        if not write_file(handle, buffer, len(chunk), ctypes.byref(count), None):
            raise ctypes.WinError()
        if count.value == 0:
            raise ConnectionError("No se pudo escribir la respuesta IPC.")
        offset += count.value


def _pipe_client(name: str, timeout_ms: int):
    wait = ctypes.windll.kernel32.WaitNamedPipeW
    wait.argtypes = [wintypes.LPCWSTR, wintypes.DWORD]
    wait.restype = wintypes.BOOL
    if not wait(name, timeout_ms):
        raise ctypes.WinError()
    open_pipe = ctypes.windll.kernel32.CreateFileW
    open_pipe.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                          wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    open_pipe.restype = wintypes.HANDLE
    handle = open_pipe(name, GENERIC_READ | GENERIC_WRITE, 0, None, OPEN_EXISTING, 0, None)
    if handle == INVALID_HANDLE_VALUE:
        raise ctypes.WinError()
    return handle


def request(action: str, root: Path = ROOT, timeout_ms: int = 5000,
            *, response_timeout: float | None = None) -> dict:
    if os.name != "nt":
        raise RuntimeError("El canal autenticado de ciclo de vida solo está disponible en Windows.")
    key = _load_key(root)
    handle = _pipe_client(pipe_name(root), timeout_ms)
    try:
        _write_frame(handle, signed_request(action, key))
        deadline = (time.monotonic() + response_timeout
                    if response_timeout is not None else None)
        response = json.loads(_read_frame(handle, deadline=deadline).decode("utf-8"))
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)
    if not isinstance(response, dict):
        raise RuntimeError("Respuesta IPC inválida.")
    return response


class LifecycleSupervisor:
    def __init__(self, root: Path = ROOT, *, manual_open: bool = False):
        self.root = root.resolve()
        self.private = private_directory(self.root)
        self.status_file = self.private / "status.json"
        self.log_file = self.private / "supervisor.log"
        self.python = self.root / ".venv" / "Scripts" / "python.exe"
        self.revision = source_revision(self.root)
        self.worker: subprocess.Popen | None = None
        self.started_at = utc_now()
        self.supervisor_process_created_at = None
        self.worker_started_at = None
        self.worker_process_created_at = None
        self.worker_instance_id: str | None = None
        self.override_period = weekend_period() if manual_open else None
        self.shutdown_pending = False
        self.shutdown_reason: str | None = None
        self.last_shutdown_reason: str | None = None
        self.stop_after_drain = False
        self.state = "STARTING"
        self.error = None
        self.backup = None
        self.known_good = None
        self.restart_count = 0
        self.crash_times: list[float] = []
        self.circuit_path = self.private / "circuit-state.json"
        self.circuit_recovery_attempted = False
        self._restore_circuit_state()
        self.worker_started_monotonic: float | None = None
        self.last_health_check_monotonic: float | None = None
        self.unhealthy_since_monotonic: float | None = None
        self.stop_requested = threading.Event()
        self.requests = queue.Queue()
        self.used_nonces: set[str] = set()
        self.mutex = None

    def _restore_circuit_state(self) -> None:
        try:
            try:
                data = json.loads(self.circuit_path.read_text(encoding="utf-8"))
            except FileNotFoundError:
                self._restore_legacy_circuit_state()
                return
            if not isinstance(data, dict) or data.get("schema_version") != "ict3.circuit/1":
                raise ValueError("invalid circuit state schema")
            state = data.get("state")
            attempted = data.get("recovery_attempted")
            restarts = data.get("restart_count")
            reason = data.get("reason")
            revision = data.get("source_revision")
            updated_at = data.get("updated_at_utc")
            if (state not in ("OPEN", "RELEASED") or type(attempted) is not bool
                    or type(restarts) is not int or restarts < 0
                    or not isinstance(reason, str) or not reason.strip()
                    or not isinstance(revision, str) or not revision
                    or not isinstance(updated_at, str)
                    or datetime.fromisoformat(updated_at).utcoffset() is None):
                raise ValueError("invalid circuit state fields")
            if state == "RELEASED":
                if attempted or not self._valid_recovery_receipt(data.get("recovery_health"), revision):
                    raise ValueError("invalid circuit release evidence")
                return
            self.state = "CIRCUIT_OPEN"
            self.error = reason
            self.restart_count = restarts
            self.circuit_recovery_attempted = attempted
        except (OSError, ValueError, TypeError):
            self.state = "CIRCUIT_OPEN_STATE_INVALID"
            self.error = "Persistent circuit state invalid; local review required."
            self.circuit_recovery_attempted = True

    def _restore_legacy_circuit_state(self) -> None:
        try:
            previous = json.loads(self.status_file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return
        if not isinstance(previous, dict):
            raise ValueError("invalid legacy supervisor state")
        state = previous.get("state")
        if not isinstance(state, str):
            raise ValueError("missing legacy supervisor state")
        if not state.startswith("CIRCUIT_OPEN"):
            return
        restarts = previous.get("restart_count", MAX_RESTARTS)
        attempted = previous.get("circuit_recovery_attempted", False)
        if type(restarts) is not int or restarts < 0 or type(attempted) is not bool:
            raise ValueError("invalid legacy circuit fields")
        self.state = state
        self.error = str(previous.get("last_error") or "Circuit open; local review required.")
        self.restart_count = restarts
        self.circuit_recovery_attempted = attempted
        self._persist_circuit_state("OPEN", reason=self.error)

    def _persist_circuit_state(self, state: str, *, reason: str, receipt: dict | None = None) -> None:
        payload = {"schema_version": "ict3.circuit/1", "state": state, "reason": reason,
                   "recovery_attempted": state == "OPEN" and self.circuit_recovery_attempted,
                   "restart_count": self.restart_count, "updated_at_utc": utc_now(),
                   "source_revision": self.revision}
        if receipt is not None:
            payload["recovery_health"] = receipt
        _atomic_json(self.circuit_path, payload)

    def _recover_circuit_once(self) -> dict:
        if not self.state.startswith("CIRCUIT_OPEN"):
            return {"ok": False, "state": self.state, "error": "RECOVER-ONCE requires CIRCUIT_OPEN."}
        if self.circuit_recovery_attempted:
            return {"ok": False, "state": self.state, "error": "The one recovery attempt was consumed; local review required."}
        weekly_state = self._weekly_state()
        if weekly_state == WEEKEND_SHUTDOWN or self.shutdown_pending:
            return {"ok": False, "state": self.state, "weekly_state": weekly_state, "error": "Weekly shutdown blocks recovery."}
        if self.worker and self.worker.poll() is None:
            return {"ok": False, "state": self.state, "error": "Worker already exists; no duplicate will start."}
        if _port_open():
            return {"ok": False, "state": self.state, "error": "Port 8766 occupied; no process will be adopted or stopped."}
        self.circuit_recovery_attempted = True
        try:
            self._persist_circuit_state("OPEN", reason=self.error or "Local review before one-shot recovery.")
            self._write_status()
        except OSError:
            self.error = "Could not record the recovery attempt; no worker was started."
            return {"ok": False, "state": self.state, "error": self.error}
        try:
            health = self._start_worker(publish_ready=False)
            receipt = self._recovery_receipt(health)
            self._persist_circuit_state("RELEASED", reason="Full health and read-only guards passed.", receipt=receipt)
        except Exception as exc:
            state = "CIRCUIT_OPEN"
            error = f"One-shot recovery rejected; circuit retained: {type(exc).__name__}."
            try:
                if self.worker and self.worker.poll() is None and not self._stop_worker():
                    state = "CIRCUIT_OPEN_STOP_BLOCKED"
                    error = "Recovery failed; controlled shutdown unconfirmed; no force stop used."
            except OSError:
                state = "CIRCUIT_OPEN_STOP_BLOCKED"
                error = "Recovery failed; controlled shutdown could not be recorded."
            self.state = state
            self.error = error
            self._write_status()
            _append_log(self.log_file, "circuit_recovery_once_failed", error_type=type(exc).__name__)
            return {"ok": False, "state": self.state, "error": self.error}
        self.circuit_recovery_attempted = False
        self.error = None
        self._publish_worker_ready()
        _append_log(self.log_file, "circuit_recovery_once_succeeded", instance_id=self.worker_instance_id,
                    revision=self.revision, mode=health["mode"], entry_authorized=health["entry_authorized"])
        return {"ok": True, "state": self.state, "health": health, "circuit": "RELEASED"}

    def _recovery_receipt(self, health: dict) -> dict:
        receipt = {
            "status": health.get("status"), "mode": health.get("mode"),
            "entry_authorized": health.get("entry_authorized"),
            "mt5_connected": (health.get("mt5") or {}).get("connected"),
            "engine": (health.get("engine") or {}).get("state"),
            "frontend_ready": health.get("frontend_ready"),
            "catalog_state": (health.get("catalog") or {}).get("state"),
            "catalog_count": (health.get("catalog") or {}).get("supported_count"),
            "source_revision": health.get("source_revision"),
        }
        if not self._valid_recovery_receipt(receipt, self.revision):
            raise RuntimeError("Health did not confirm revision, feed, engine, catalog and read-only guards.")
        return receipt

    @staticmethod
    def _valid_recovery_receipt(receipt: dict | None, revision: str) -> bool:
        return (isinstance(receipt, dict)
                and receipt.get("status") == "HEALTHY"
                and receipt.get("mode") == "OBSERVE_ONLY_NO_ORDER"
                and receipt.get("entry_authorized") is False
                and receipt.get("mt5_connected") is True
                and receipt.get("engine") == "LIVE"
                and receipt.get("frontend_ready") is True
                and receipt.get("catalog_state") == "CURRENT"
                and type(receipt.get("catalog_count")) is int and receipt["catalog_count"] == 33
                and receipt.get("source_revision") == revision)

    def _weekly_state(self) -> str:
        period = weekend_period()
        if period is None:
            return "NORMAL"
        return WEEKEND_OVERRIDE if self.override_period == period else WEEKEND_SHUTDOWN

    def _write_status(self) -> dict:
        payload = {"schema_version": "ict3.server-lifecycle/1.0",
                   "repository": str(self.root), "supervisor_pid": os.getpid(),
                   "supervisor_executable": sys.executable,
                   "supervisor_process_created_at_utc": self.supervisor_process_created_at,
                   "worker_pid": self.worker.pid if self.worker and self.worker.poll() is None else None,
                   "worker_process_created_at_utc": self.worker_process_created_at,
                   "worker_instance_id": self.worker_instance_id,
                   "worker_executable": str(self.python), "source_revision": self.revision,
                   "active_application_revision": self.revision,
                   "worker_command": [str(self.python), str(self.root / "smc.py"),
                                      "serve", "--managed"],
                   "supervisor_command": [str(self.python), str(self.root / "server_lifecycle.py"),
                                          "supervisor"],
                   "state": self.state, "started_at_utc": self.started_at,
                   "worker_started_at_utc": self.worker_started_at,
                   "restart_count": self.restart_count, "last_error": self.error,
                   "circuit_recovery_attempted": self.circuit_recovery_attempted,
                   "weekly_state": self._weekly_state(),
                   "shutdown_reason_pending": self.shutdown_reason if self.shutdown_pending else None,
                   "last_shutdown_reason": self.last_shutdown_reason,
                   "last_state_backup": self.backup,
                   "mode": "OBSERVE_ONLY_NO_ORDER", "entry_authorized": False}
        _atomic_json(self.status_file, payload)
        return payload

    def _acquire_mutex(self) -> None:
        identity = hashlib.sha256(str(self.root).casefold().encode("utf-8")).hexdigest()[:20]
        create_mutex = ctypes.windll.kernel32.CreateMutexW
        create_mutex.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
        create_mutex.restype = wintypes.HANDLE
        self.mutex = create_mutex(None, False, "Local\\ICT3-Supervisor-" + identity)
        if not self.mutex:
            raise ctypes.WinError()
        if ctypes.windll.kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
            raise RuntimeError("Ya existe un supervisor para este repositorio.")

    def _start_worker(self, *, publish_ready: bool = True) -> dict:
        if self._weekly_state() == WEEKEND_SHUTDOWN:
            raise RuntimeError(WEEKEND_SHUTDOWN)
        if self.shutdown_pending:
            raise RuntimeError("El apagado anterior todavía está pendiente.")
        self.stop_after_drain = False
        _check_environment(self.root)
        if _port_open():
            health = _health()
            owner = "ICT 3.0 antiguo" if health and health.get("repository") == str(self.root) else "proceso no identificado"
            raise RuntimeError(f"Puerto 8766 ocupado por {owner}; no se detendrá ni adoptará.")
        self.worker_started_at = utc_now()
        self.worker_started_monotonic = time.monotonic()
        self.worker_instance_id = uuid.uuid4().hex
        env = {**os.environ, "ICT3_INSTANCE_ID": self.worker_instance_id,
               "ICT3_WEEKEND_OVERRIDE": "1" if self._weekly_state() == WEEKEND_OVERRIDE else "0"}
        with (self.private / "worker.log").open("a", encoding="utf-8") as log:
            self.worker = subprocess.Popen(
                [str(self.python), str(self.root / "smc.py"), "serve", "--managed"],
                cwd=str(self.root), stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", env=env,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.worker_process_created_at = _process_creation_utc(self.worker._handle)
        self.last_health_check_monotonic = None
        self.unhealthy_since_monotonic = None
        self.state = "STARTING_WORKER"
        self.error = None
        self._write_status()
        try:
            health = _wait_health(self.revision, self.root, self.worker.pid, self.worker_instance_id)
            if self.known_good is None:
                self.known_good = archive_source_set(self.root)
                _append_log(self.log_file, "known_good_release_archived", release=self.known_good)
        except Exception:
            child = self.worker
            if child and child.poll() is None:
                if not self._stop_worker():
                    self.state = "STOP_BLOCKED_UNRESPONSIVE"
                    self._write_status()
                    raise RuntimeError("Falló la comprobación de salud y el proceso no confirmó "
                                       "apagado controlado; no se reintentará ni forzará.")
            else:
                self.worker = None
                self.worker_process_created_at = None
                self.worker_instance_id = None
            raise
        if publish_ready:
            self._publish_worker_ready()
        return health

    def _publish_worker_ready(self) -> None:
        self.state = "RUNNING"
        self._write_status()
        _append_log(self.log_file, "worker_started", pid=self.worker.pid,
                    instance_id=self.worker_instance_id, revision=self.revision,
                    weekly_state=self._weekly_state(), mode="OBSERVE_ONLY_NO_ORDER")

    def _finish_stop(self, worker: subprocess.Popen | None) -> bool:
        reason = self.shutdown_reason
        self.worker = None
        self.worker_process_created_at = None
        self.worker_instance_id = None
        self.worker_started_monotonic = None
        self.shutdown_pending = False
        self.shutdown_reason = None
        code = worker.returncode if worker is not None else None
        if code not in (None, 0) or (reason == WEEKEND_SHUTDOWN and _port_open()):
            self.state = "STOP_VERIFICATION_FAILED"
            self.error = (f"El proceso terminó con código {code}. Revisar el log del worker."
                          if code not in (None, 0)
                          else "El puerto 8766 continúa ocupado después del cierre.")
            self._write_status()
            _append_log(self.log_file, "stop_verification_failed", reason=reason,
                        exit_code=code, error=self.error)
            return False
        self.state = "STOPPED"
        self.error = None
        self.last_shutdown_reason = reason
        self._write_status()
        _append_log(self.log_file, "worker_stopped", exit_code=code, reason=reason)
        return True

    def _stop_worker(self, *, reason: str | None = None) -> bool:
        worker = self.worker
        if not self.shutdown_pending:
            self.shutdown_reason = reason
            if worker is None or worker.poll() is not None:
                return self._finish_stop(worker)
            self.shutdown_pending = True
            self.state = "STOPPING_WORKER"
            try:
                self._write_status()
            except OSError:
                # A failed status write must not prevent sending the controlled stop.
                pass
            try:
                if worker.stdin:
                    command = {"action": "STOP"}
                    if reason:
                        command["reason"] = reason
                    worker.stdin.write(json.dumps(command) + "\n")
                    worker.stdin.flush()
            except (BrokenPipeError, OSError, ValueError):
                pass
        try:
            worker.wait(timeout=STOP_TIMEOUT)
        except subprocess.TimeoutExpired:
            self.state = "STOP_BLOCKED_UNRESPONSIVE"
            self.error = ("El worker no confirmó el apagado controlado. No se forzó su terminación "
                          "y no se iniciará otro proceso en 8766.")
            self._write_status()
            _append_log(self.log_file, "stop_timeout", pid=worker.pid, reason=self.shutdown_reason,
                        policy="never_force_terminate")
            return False
        return self._finish_stop(worker)

    def _reconcile_weekend(self) -> dict:
        weekly_state = self._weekly_state()
        if weekly_state != WEEKEND_SHUTDOWN:
            return {"ok": True, "weekly_state": weekly_state, "state": self.state}
        if self.shutdown_pending:
            return {"ok": False, "weekly_state": weekly_state,
                    "state": self.state, "error": self.error or "El worker está cerrando."}
        if self.state == "STOP_VERIFICATION_FAILED":
            # The worker is gone, but its persistence or listener verification failed.
            self.stop_requested.set()
            return {"ok": False, "weekly_state": weekly_state,
                    "state": self.state, "error": self.error}
        self.stop_after_drain = True
        ok = self._stop_worker(reason=WEEKEND_SHUTDOWN)
        if ok:
            self.stop_requested.set()
        return {"ok": ok, "weekly_state": weekly_state, "state": self.state,
                "reason": self.last_shutdown_reason, "error": self.error}

    def _predeploy_checks(self) -> None:
        _check_environment(self.root)
        if self.known_good:
            manifest = _release_manifest(Path(self.known_good["path"]))
            prior_paths = {item["path"] for item in manifest["files"]}
            current_paths = {path.relative_to(self.root).as_posix()
                             for path in _application_sources(self.root)}
            if prior_paths != current_paths:
                raise RuntimeError("RELOAD rechazado: cambió el conjunto de archivos fuente. "
                                   "Requiere revisión y archivo explícito antes de desplegar.")
        command = [str(self.python), "-m", "pytest", "-q", "-p", "no:cacheprovider",
                   *RELOAD_TESTS]
        result = subprocess.run(command, cwd=str(self.root), capture_output=True, text=True,
                                timeout=600, check=False)
        tail = (result.stdout + "\n" + result.stderr)[-6000:]
        _append_log(self.log_file, "reload_tests", exit_code=result.returncode, output_tail=tail)
        if result.returncode:
            raise RuntimeError("Fallaron las pruebas de actualización; el worker actual sigue activo. "
                               + tail)
        self.revision = source_revision(self.root)

    def _restart_worker(self, *, reload_code: bool = False) -> dict:
        previous_revision = self.revision
        previous_release = self.known_good
        if reload_code:
            self._predeploy_checks()
        if self._weekly_state() == WEEKEND_SHUTDOWN:
            raise RuntimeError(WEEKEND_SHUTDOWN)
        self.backup = snapshot_state(self.root)
        _append_log(self.log_file, "state_backup_created", backup=self.backup)
        if not self._stop_worker():
            raise RuntimeError(self.error)
        candidate_revision = source_revision(self.root)
        try:
            health = self._start_worker()
        except Exception as candidate_error:
            if not reload_code or previous_release is None:
                raise
            if self.worker and not self._stop_worker():
                raise RuntimeError("Falló el candidato y no confirmó apagado. "
                                   "Se conserva el proceso actual sin restaurar fuentes.") from candidate_error
            try:
                restore_source_set(self.root, Path(previous_release["path"]), previous_revision)
                self.revision = previous_revision
                health = self._start_worker()
            except Exception as rollback_error:
                self.state = "RECOVERY_REQUIRED"
                self.error = (f"Falló el candidato ({candidate_error}) y también el rollback "
                              f"({rollback_error}); no se forzó ningún proceso.")
                self._write_status()
                _append_log(self.log_file, "rollback_failed", candidate_error=str(candidate_error),
                            rollback_error=str(rollback_error))
                raise RuntimeError(self.error) from rollback_error
            self.state = "RUNNING_ROLLED_BACK"
            self.error = f"Candidato rechazado; se restauró {previous_revision}."
            self._write_status()
            _append_log(self.log_file, "candidate_rolled_back", candidate_revision=candidate_revision,
                        restored_revision=previous_revision, candidate_error=str(candidate_error))
            return {"health": health, "rolled_back": True, "error": self.error}
        if reload_code:
            self.known_good = archive_source_set(self.root)
            _append_log(self.log_file, "known_good_release_updated", release=self.known_good)
        return health

    def _worker_health_issue(self, health: dict | None) -> str | None:
        if not self.worker or self.worker.poll() is not None:
            return None
        if health is None:
            return "HEALTH_UNREACHABLE"
        if not _managed_health_ready(
                health, self.revision, self.root, self.worker.pid, self.worker_instance_id):
            return "HEALTH_IDENTITY_MISMATCH"
        if health.get("engine", {}).get("state") != "LIVE":
            return "ENGINE_NOT_LIVE"
        if health.get("status") != "HEALTHY" or health.get("mt5_connected") is not True:
            return "HEALTH_DEGRADED"
        return None

    def _poll_worker_health(self, now: float) -> dict | None:
        if (not self.worker or self.worker.poll() is not None or self.shutdown_pending
                or (self.last_health_check_monotonic is not None
                    and now - self.last_health_check_monotonic < HEALTH_POLL_SECONDS)):
            return None
        self.last_health_check_monotonic = now
        issue = self._worker_health_issue(_health())
        if issue is None:
            self.unhealthy_since_monotonic = None
            return {"state": "HEALTHY"}
        if self.unhealthy_since_monotonic is None:
            self.unhealthy_since_monotonic = now
            return {"state": "WAITING", "issue": issue}
        if now - self.unhealthy_since_monotonic < HEALTH_FAILURE_GRACE_SECONDS:
            return {"state": "WAITING", "issue": issue}
        return {"state": "PERSISTENT", "issue": issue}

    def _recover_unhealthy_worker(self, issue: str, now: float) -> dict:
        ran_for = (now - self.worker_started_monotonic
                   if self.worker_started_monotonic is not None else 0)
        self.crash_times, circuit_open = record_crash(self.crash_times, now, ran_for)
        self.restart_count = len(self.crash_times)
        _append_log(self.log_file, "worker_health_failed", issue=issue,
                    restart_number=self.restart_count, uptime_seconds=ran_for)
        if circuit_open:
            stopped = self._stop_worker(reason=HEALTH_RESTART_REASON)
            if not stopped:
                self.state = "CIRCUIT_OPEN_STOP_BLOCKED"
                self.error = ("La salud del worker persistió como no recuperable, pero el proceso "
                              "no confirmó el apagado controlado.")
            else:
                self.state = "CIRCUIT_OPEN"
                self.error = ("La salud del worker falló 3 veces en 10 minutos; el circuito quedó "
                              "abierto y requiere revisión local.")
            self._write_status()
            self._persist_circuit_state("OPEN", reason=self.error or "Circuit open.")
            return {"state": "CIRCUIT_OPEN", "stopped": stopped, "issue": issue}
        self.state = "RECOVERING_UNHEALTHY_WORKER"
        self.error = f"Reinicio controlado por salud persistente: {issue}"
        self._write_status()
        try:
            health = self._restart_worker()
        except (OSError, RuntimeError, ValueError, TimeoutError,
                subprocess.SubprocessError) as exc:
            self.error = str(exc)
            self.state = "RECOVERY_WAIT"
            self._write_status()
            _append_log(self.log_file, "health_recovery_failed", issue=issue,
                        error=self.error, restart_number=self.restart_count)
            return {"state": "RECOVERY_WAIT", "error": self.error, "issue": issue}
        self.unhealthy_since_monotonic = None
        self.last_health_check_monotonic = now
        self.state = "RUNNING"
        self.error = None
        self._write_status()
        return {"state": "RECOVERED", "issue": issue, "health": health}

    def _status(self) -> dict:
        payload = self._write_status()
        health = _health()
        payload["http_health"] = health
        payload["port_8766_open"] = _port_open()
        payload["revision_matches"] = bool(
            health and health.get("source_revision") == self.revision)
        payload["worker_ready"] = bool(
            self.worker and self.worker.poll() is None and not self.shutdown_pending
            and _managed_health_ready(health, self.revision, self.root,
                                      self.worker.pid, self.worker_instance_id))
        payload["http_worker_pid"] = health["pid"] if payload["worker_ready"] else None
        return payload

    def _handle(self, action: str) -> dict:
        if self.state.startswith("CIRCUIT_OPEN"):
            if action == "START":
                return self._recover_circuit_once()
            if action in {"OPEN-APP", "RESTART", "RELOAD"}:
                return {"ok": False, "state": self.state, "error": "Circuit is open; local review required before start."}
        if action == "RECOVER-ONCE": return self._recover_circuit_once()
        if action == "STATUS":
            return {"ok": True, "status": self._status()}
        if action == "HEALTH":
            status = self._status()
            health = status["http_health"]
            ok = bool(status["worker_ready"]
                      and health and health.get("mt5_connected") is True
                      and status["weekly_state"] != WEEKEND_SHUTDOWN)
            return {"ok": ok, "status": status}
        if action == "RECONCILE-WEEKEND":
            return self._reconcile_weekend()
        if action == "OPEN-APP" and self._weekly_state() == WEEKEND_SHUTDOWN:
            if self.worker or self.shutdown_pending:
                result = self._reconcile_weekend()
                result["ok"] = False
                result["error"] = (result["error"] or
                                   "El cierre semanal terminó. Abre la aplicación de nuevo para iniciar una excepción.")
                return result
            self.override_period = weekend_period()
            _append_log(self.log_file, "weekend_exception_requested", period=self.override_period,
                        reason=WEEKEND_OVERRIDE)
        if action in {"START", "RESTART", "RELOAD"} and self._weekly_state() == WEEKEND_SHUTDOWN:
            return {"ok": False, "weekly_state": WEEKEND_SHUTDOWN, "error": WEEKEND_SHUTDOWN}
        if action != "STOP" and self.shutdown_pending:
            return {"ok": False, "state": self.state, "error": self.error or "El worker está cerrando."}
        if action in {"START", "OPEN-APP"}:
            if self.worker and self.worker.poll() is None:
                health = _wait_health(self.revision, self.root, self.worker.pid,
                                      self.worker_instance_id, timeout=5)
                return {"ok": True, "already_running": True, "health": health,
                        "weekly_state": self._weekly_state()}
            return {"ok": True, "health": self._start_worker(), "weekly_state": self._weekly_state()}
        if action == "STOP":
            self.stop_after_drain = True
            ok = self._stop_worker()
            if ok:
                self.stop_requested.set()
            return {"ok": ok, "state": self.state, "error": self.error}
        if action in {"RESTART", "RELOAD"}:
            try:
                result = self._restart_worker(reload_code=action == "RELOAD")
            except Exception as exc:
                self.error = str(exc)
                if self.worker is None:
                    self.state = "RECOVERY_REQUIRED"
                self._write_status()
                _append_log(self.log_file, "restart_failed", action=action, error=self.error)
                return {"ok": False, "state": self.state, "error": self.error}
            if result.get("rolled_back"):
                return {"ok": False, "rolled_back": True, "health": result["health"],
                        "error": result["error"], "state_backup": self.backup}
            return {"ok": True, "health": result, "state_backup": self.backup}
        return {"ok": False, "error": "Operación no permitida."}

    def _serve_pipe(self, sid: str) -> None:
        name = pipe_name(self.root)
        connect_pipe = ctypes.windll.kernel32.ConnectNamedPipe
        connect_pipe.argtypes = [wintypes.HANDLE, wintypes.LPVOID]
        connect_pipe.restype = wintypes.BOOL
        disconnect_pipe = ctypes.windll.kernel32.DisconnectNamedPipe
        disconnect_pipe.argtypes = [wintypes.HANDLE]
        disconnect_pipe.restype = wintypes.BOOL
        close_handle = ctypes.windll.kernel32.CloseHandle
        close_handle.argtypes = [wintypes.HANDLE]
        close_handle.restype = wintypes.BOOL
        while not self.stop_requested.is_set():
            handle = None
            job = None
            try:
                handle = _make_pipe(name, sid)
                connected = connect_pipe(handle, None)
                if not connected and ctypes.windll.kernel32.GetLastError() != ERROR_PIPE_CONNECTED:
                    raise ctypes.WinError()
                action = verify_request(_read_frame(handle, deadline=time.monotonic() + 5),
                                        _load_key(self.root), self.used_nonces)
                job = {"action": action, "event": threading.Event(), "delivered": threading.Event(),
                       "response": None}
                self.requests.put(job)
                job["event"].wait()
                response = job["response"] or {"ok": False, "error": "Supervisor detenido."}
                _write_frame(handle, json.dumps(response, ensure_ascii=False).encode("utf-8"))
                # Flush the reply before disconnecting. A byte-mode pipe may
                # otherwise report ERROR_PIPE_NOT_CONNECTED to a reading client.
                flush = ctypes.windll.kernel32.FlushFileBuffers
                flush.argtypes = [wintypes.HANDLE]
                flush.restype = wintypes.BOOL
                if not flush(handle):
                    raise ctypes.WinError()
            except Exception as exc:
                if handle:
                    try:
                        _write_frame(handle, json.dumps({"ok": False, "error": str(exc)}).encode("utf-8"))
                    except Exception:
                        pass
            finally:
                if job is not None:
                    job["delivered"].set()
                if handle:
                    disconnect_pipe(handle)
                    close_handle(handle)

    def run(self) -> int:
        if os.name != "nt":
            raise RuntimeError("El supervisor requiere Windows.")
        _check_environment(self.root)
        _secure_private_directory(self.root)
        self._acquire_mutex()
        _ensure_key(self.root)
        sid = _current_user_sid()
        server = threading.Thread(target=self._serve_pipe, args=(sid,),
                                  name="ict3-lifecycle-control", daemon=True)
        server.start()
        _append_log(self.log_file, "supervisor_started", pid=os.getpid(),
                    repository=str(self.root), revision=self.revision,
                    mode="OBSERVE_ONLY_NO_ORDER")
        self.supervisor_process_created_at = _process_creation_utc(
            ctypes.windll.kernel32.GetCurrentProcess())
        self._write_status()
        failures = self.restart_count
        retry_at = float("inf") if self.state.startswith("CIRCUIT_OPEN") else time.monotonic()
        try:
            if self._weekly_state() != WEEKEND_SHUTDOWN and self.override_period:
                _append_log(self.log_file, "weekend_exception_requested", period=self.override_period,
                            reason=WEEKEND_OVERRIDE)
            while not self.stop_requested.is_set():
                if self.shutdown_pending and self.worker.poll() is not None:
                    if self._finish_stop(self.worker) and self.stop_after_drain:
                        self.stop_requested.set()
                        break
                    retry_at = 0
                if self._weekly_state() == WEEKEND_SHUTDOWN:
                    self._reconcile_weekend()
                    if self.stop_requested.is_set():
                        break
                if self.worker and self.worker.poll() is not None:
                    exit_code = self.worker.returncode
                    ran_for = (time.monotonic() - self.worker_started_monotonic
                               if self.worker_started_monotonic is not None else 0)
                    self.worker = None
                    self.worker_started_monotonic = None
                    self.worker_process_created_at = None
                    self.worker_instance_id = None
                    now = time.monotonic()
                    self.crash_times, circuit_open = record_crash(
                        self.crash_times, now, ran_for)
                    failures = len(self.crash_times)
                    self.restart_count = failures
                    _append_log(self.log_file, "worker_crashed", exit_code=exit_code,
                                restart_number=failures, uptime_seconds=ran_for)
                    if circuit_open:
                        self.state = "CIRCUIT_OPEN"
                        self.error = ("Se produjeron 3 caídas en 10 minutos; el circuito quedó abierto "
                                      "y requiere revisión local.")
                        self._persist_circuit_state("OPEN", reason=self.error or "Circuit open.")
                        self._write_status()
                        retry_at = float("inf")
                    else:
                        retry_at = now + min(2 ** (failures - 1), 8)
                if (self.worker and self.worker.poll() is None and not self.shutdown_pending
                        and not self.state.startswith("CIRCUIT_OPEN")):
                    observation = self._poll_worker_health(time.monotonic())
                    if observation and observation["state"] == "PERSISTENT":
                        recovery = self._recover_unhealthy_worker(
                            observation["issue"], time.monotonic())
                        if recovery["state"] == "CIRCUIT_OPEN":
                            retry_at = float("inf")
                        elif recovery["state"] == "RECOVERY_WAIT":
                            retry_at = time.monotonic() + min(
                                2 ** (max(self.restart_count, 1) - 1), 8)
                if (not self.worker and retry_at and time.monotonic() >= retry_at
                        and self._weekly_state() != WEEKEND_SHUTDOWN):
                    try:
                        self._start_worker()
                        retry_at = 0
                    except Exception as exc:
                        failures += 1
                        self.restart_count = failures
                        self.error = str(exc)
                        if failures >= MAX_RESTARTS:
                            self.state = "CIRCUIT_OPEN"
                            self._persist_circuit_state("OPEN", reason=self.error or "Circuit open.")
                            retry_at = float("inf")
                        else:
                            self.state = "RECOVERY_WAIT"
                            retry_at = time.monotonic() + min(2 ** (failures - 1), 8)
                        self._write_status()
                        _append_log(self.log_file, "recovery_attempt_failed", attempt=failures,
                                    retry_at_monotonic=retry_at, error=self.error)
                try:
                    job = self.requests.get(timeout=0.2)
                except queue.Empty:
                    continue
                try:
                    job["response"] = self._handle(job["action"])
                except Exception as exc:
                    job["response"] = {"ok": False, "error": str(exc), "state": self.state}
                finally:
                    job["event"].set()
                if self.stop_requested.is_set():
                    job["delivered"].wait(1.0)
            if self.state == "STOP_VERIFICATION_FAILED":
                return 2
            if not self.state.startswith("CIRCUIT_OPEN"):
                self.state = "STOPPED"
            self._write_status()
            return 0
        finally:
            self.stop_requested.set()
            if self.worker and self.worker.poll() is None:
                self._stop_worker()
            if self.mutex:
                ctypes.windll.kernel32.CloseHandle(self.mutex)
            _append_log(self.log_file, "supervisor_stopped", state=self.state)


@contextmanager
def _launch_lock(root: Path = ROOT):
    """Serialize concurrent desktop and CLI launchers before spawning a supervisor."""
    if os.name != "nt":
        raise RuntimeError("El supervisor requiere Windows.")
    kernel = ctypes.windll.kernel32
    create = kernel.CreateMutexW
    create.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    create.restype = wintypes.HANDLE
    wait = kernel.WaitForSingleObject
    wait.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    wait.restype = wintypes.DWORD
    release = kernel.ReleaseMutex
    release.argtypes = [wintypes.HANDLE]
    release.restype = wintypes.BOOL
    identity = hashlib.sha256(str(root.resolve()).casefold().encode("utf-8")).hexdigest()[:20]
    handle = create(None, False, "Local\\ICT3-Launch-" + identity)
    if not handle:
        raise ctypes.WinError()
    try:
        if wait(handle, (HEALTH_TIMEOUT + STOP_TIMEOUT + 15) * 1000) not in (0, 0x80):
            raise RuntimeError("Otro lanzador todavía está comprobando el servidor de ICT 3.0.")
        try:
            yield
        finally:
            release(handle)
    finally:
        kernel.CloseHandle(handle)


def _start_supervisor(*, manual_open: bool = False) -> dict:
    if os.name != "nt":
        raise RuntimeError("El supervisor requiere Windows.")
    _check_environment(ROOT)
    offline = offline_status(ROOT)
    if offline["supervisor_identity_state"] == "PRESENT_BUT_PIPE_UNREACHABLE":
        raise RuntimeError("El supervisor registrado aún está activo. Revisa su canal de control "
                           "y el registro antes de iniciar otro proceso.")
    if offline["worker_identity_state"] == "PRESENT_UNSUPERVISED":
        raise RuntimeError("Se encontró el proceso registrado sin su supervisor. "
                           "Espera su salida controlada o consulta el diagnóstico.")
    if offline["port_8766_open"]:
        existing = offline.get("http_health")
        if existing and existing.get("repository") == str(ROOT.resolve()):
            raise RuntimeError("El servidor ya responde, pero todavía no está bajo este supervisor. "
                               "No se adoptará ni terminará automáticamente.")
        raise RuntimeError("El puerto 8766 está ocupado por otro proceso.")
    _ensure_key(ROOT)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
    command = [str(ROOT / ".venv" / "Scripts" / "python.exe"),
               str(ROOT / "server_lifecycle.py"), "supervisor"]
    if manual_open:
        command.append("--manual-open")
    with LOG_FILE.open("a", encoding="utf-8") as log:
        supervisor = subprocess.Popen(command, cwd=str(ROOT), stdin=subprocess.DEVNULL,
                                      stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
    action = "OPEN-APP" if manual_open else "START"
    last_error = None
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        try:
            result = request(action, ROOT, timeout_ms=500,
                             response_timeout=HEALTH_TIMEOUT + STOP_TIMEOUT + 5)
        except (OSError, RuntimeError) as exc:
            last_error = exc
            time.sleep(0.2)
        else:
            return {**result, "supervisor_pid": supervisor.pid}
    raise RuntimeError(f"El supervisor no confirmó el servicio. PID={supervisor.pid}; "
                       f"revisa {LOG_FILE}: {last_error}")


def _reconcile_offline(error: Exception) -> dict:
    offline = offline_status(ROOT)
    stored = offline.get("stored_status", {})
    uncertain_worker = (offline["worker_identity_state"] == "PRESENT_UNSUPERVISED"
                        or (offline["worker_identity_state"] == "UNKNOWN"
                            and type(stored.get("worker_pid")) is int))
    supervisor_pending = (offline["supervisor_identity_state"] == "PRESENT_BUT_PIPE_UNREACHABLE"
                          and stored.get("state") != "STOPPED")
    blocked = stored.get("state") in {"STOPPING_WORKER", "STOP_BLOCKED_UNRESPONSIVE",
                                      "STOP_VERIFICATION_FAILED"}
    if offline["port_8766_open"] or uncertain_worker or supervisor_pending or blocked:
        message = f"No se pudo verificar el apagado semanal. Revisa el estado del supervisor: {error}"
        _append_log(LOG_FILE, "weekend_shutdown_blocked", reason=WEEKEND_SHUTDOWN,
                    error=message, prior_state=stored.get("state"))
        return {"ok": False, "error": message, "status": offline}
    _append_log(LOG_FILE, "weekend_shutdown_verified_offline", reason=WEEKEND_SHUTDOWN)
    return {"ok": True, "state": "STOPPED", "weekly_state": WEEKEND_SHUTDOWN,
            "reason": WEEKEND_SHUTDOWN}


def _reconcile_weekend() -> dict:
    if weekend_period() is None:
        return {"ok": True, "weekly_state": "NORMAL"}
    try:
        result = request("RECONCILE-WEEKEND", ROOT, response_timeout=STOP_TIMEOUT + 10)
        if not result.get("ok"):
            _append_log(LOG_FILE, "weekend_shutdown_blocked", reason=WEEKEND_SHUTDOWN,
                        error=result.get("error"), prior_state=result.get("state"))
        return result
    except Exception as exc:
        return _reconcile_offline(exc)


def _do(action: str) -> dict:
    if action == "RECONCILE-WEEKEND":
        return _reconcile_weekend()
    if action == "RECOVER-ONCE":
        return request(action, ROOT, response_timeout=HEALTH_TIMEOUT + STOP_TIMEOUT + 5)
    if action in {"START", "OPEN-APP"}:
        if action == "START" and weekend_period() is not None:
            return {"ok": False, "weekly_state": WEEKEND_SHUTDOWN, "error": WEEKEND_SHUTDOWN}
        with _launch_lock(ROOT):
            try:
                return request(action, ROOT, timeout_ms=500,
                               response_timeout=HEALTH_TIMEOUT + STOP_TIMEOUT + 5)
            except (OSError, RuntimeError):
                return _start_supervisor(manual_open=action == "OPEN-APP")
    if action in {"STATUS", "HEALTH"}:
        try:
            return request(action, ROOT, response_timeout=10)
        except Exception as exc:
            offline = offline_status(ROOT)
            offline["management_channel_error"] = str(exc)
            return offline
    return request(action, ROOT)


def main(argv=None, *, startup_diagnostic=None) -> int:
    parser = argparse.ArgumentParser(description="Ciclo de vida local y autenticado de ICT 3.0.")
    parser.add_argument("operation", choices=("start", "stop", "restart", "status",
                                              "health", "reload", "supervisor",
                                              "open-app", "reconcile-weekend", "recover-once"))
    parser.add_argument("--manual-open", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.manual_open and args.operation != "supervisor":
        parser.error("--manual-open solo se admite al iniciar el supervisor.")
    try:
        if args.operation == "supervisor":
            try:
                if not args.manual_open and weekend_period() is not None:
                    result = _reconcile_weekend()
                    return 0 if result.get("ok") else 2
                if args.manual_open:
                    return LifecycleSupervisor(ROOT, manual_open=True).run()
                return LifecycleSupervisor(ROOT).run()
            except KeyboardInterrupt:
                try:
                    _append_log(LOG_FILE, "supervisor_interrupted",
                                reason="keyboard_interrupt", exit_code=130)
                except Exception:
                    pass
                return 130
            except Exception as exc:
                try:
                    _append_log(LOG_FILE, "supervisor_startup_failed",
                                error_type=type(exc).__name__, error=str(exc),
                                traceback=traceback.format_exc())
                except Exception:
                    pass
                if startup_diagnostic is not None:
                    try:
                        startup_diagnostic("supervisor_startup_failed",
                                           error_type=type(exc).__name__, error=str(exc))
                    except Exception:
                        pass
                return 1
        result = _do(args.operation.upper())
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result.get("ok") else 2
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
