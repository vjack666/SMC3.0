"""Exercise real Windows supervisor, IPC and process ownership on an isolated port."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

import pytest


ROOT = Path(__file__).resolve().parent
pytestmark = pytest.mark.skipif(
    os.name != "nt" or os.environ.get("ICT3_LIFECYCLE_LIVE_IPC") != "1",
    reason="requires an interactive Windows user with local IPC access",
)

WORKER = """\
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import socket
import sys
from threading import Thread
import time
from server_lifecycle import HOST, PORT, ROOT, source_revision

revision = source_revision()
state_path = ROOT / "data" / "checkpoint.json"

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({
            "repository": str(ROOT),
            "source_revision": revision,
            "pid": os.getpid(),
            "instance_id": os.environ["ICT3_INSTANCE_ID"],
            "engine": {"state": "LIVE"},
            "frontend_ready": True,
            "mt5_connected": True,
            "status": "HEALTHY",
            "mode": "OBSERVE_ONLY_NO_ORDER",
            "entry_authorized": False,
        }).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

class Server(HTTPServer):
    allow_reuse_address = False

with Server((HOST, PORT), Handler, bind_and_activate=False) as server:
    server.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    server.server_bind()
    server.server_activate()
    def stop():
        command = json.loads(sys.stdin.readline() or "{}")
        if command.get("action") == "STOP":
            state = json.loads(state_path.read_text())
            state["last_stop"] = command.get("reason")
            staging = state_path.with_suffix(".tmp")
            staging.write_text(json.dumps(state))
            staging.replace(state_path)
        server.shutdown()
    Thread(target=stop, daemon=True).start()
    def crash_on_fixture_request():
        trigger = ROOT / "simulate-worker-crash"
        while True:
            if trigger.exists():
                trigger.unlink()
                os._exit(7)
            time.sleep(0.05)
    Thread(target=crash_on_fixture_request, daemon=True).start()
    server.serve_forever(0.05)
"""


def cli(root, interpreter, *args, timeout=30):
    return subprocess.run(
        [interpreter, root / "server_lifecycle.py", *args],
        cwd=root, capture_output=True, encoding="utf-8", errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        creationflags=subprocess.CREATE_NO_WINDOW, timeout=timeout,
    )


def output(result, *, ok=True):
    assert (result.returncode == 0) is ok, result.stdout + result.stderr
    return json.loads(result.stdout or result.stderr)


def change_clock(root, value):
    path = root / "simulated-time.txt"
    staging = path.with_suffix(".tmp")
    staging.write_text(value, encoding="ascii")
    staging.replace(path)


@pytest.fixture
def isolated_supervisor(tmp_path):
    root = tmp_path
    real_venv = Path(sys.prefix)
    test_venv = root / ".venv"
    (test_venv / "Scripts").mkdir(parents=True)
    shutil.copy2(real_venv / "pyvenv.cfg", test_venv / "pyvenv.cfg")
    interpreter = test_venv / "Scripts" / "python.exe"
    shutil.copy2(real_venv / "Scripts" / "python.exe", interpreter)
    with socket.socket() as candidate:
        candidate.bind(("127.0.0.1", 0))
        port = candidate.getsockname()[1]
    assert port != 8766
    source = (ROOT / "server_lifecycle.py").read_text(encoding="utf-8")
    assert source.count("PORT = 8766") == 1
    (root / "server_lifecycle.py").write_text(source.replace("PORT = 8766", f"PORT = {port}"),
                                               encoding="utf-8")
    policy = (ROOT / "ict3_weekend.py").read_text(encoding="utf-8")
    assert policy.count("now = datetime.now(timezone.utc)") == 1
    policy = "from pathlib import Path\n" + policy.replace(
        "now = datetime.now(timezone.utc)",
        'now = datetime.fromisoformat(Path(__file__).with_name("simulated-time.txt").read_text())',
    )
    (root / "ict3_weekend.py").write_text(policy, encoding="utf-8")
    (root / "smc.py").write_text(WORKER, encoding="utf-8")
    (root / "MetaTrader5.py").touch()
    (root / "pandas.py").touch()
    (root / "data").mkdir()
    (root / "data" / "cuenta.json").write_text("{}")
    (root / "data" / "checkpoint.json").write_text('{"checkpoint": 42}')
    change_clock(root, "2026-12-04T14:59:59-05:00")
    try:
        yield root, interpreter, port
    finally:
        cli(root, interpreter, "stop")


def test_weekend_transition_override_and_monday_with_windows_processes(isolated_supervisor):
    root, interpreter, port = isolated_supervisor
    with ThreadPoolExecutor(2) as pool:
        requests = [pool.submit(cli, root, interpreter, "open-app") for _ in range(2)]
        opened = [output(request.result()) for request in requests]
    first = opened[0]["health"]
    assert first["instance_id"] == opened[1]["health"]["instance_id"]
    status = output(cli(root, interpreter, "status"))["status"]
    assert status["http_worker_pid"] == first["pid"]
    assert status["worker_ready"] is True

    change_clock(root, "2026-12-04T15:00:00-05:00")
    shutdown = output(cli(root, interpreter, "reconcile-weekend"))
    assert shutdown["reason"] == "WEEKEND_SCHEDULED_SHUTDOWN"
    with socket.socket() as check:
        assert check.connect_ex(("127.0.0.1", port)) != 0
    checkpoint = json.loads((root / "data" / "checkpoint.json").read_text())
    assert checkpoint == {"checkpoint": 42, "last_stop": "WEEKEND_SCHEDULED_SHUTDOWN"}
    assert output(cli(root, interpreter, "start"), ok=False)["error"] == "WEEKEND_SCHEDULED_SHUTDOWN"
    # This is the same entry point Windows runs after an interrupted logon.
    assert cli(root, interpreter, "supervisor").returncode == 0

    manual = output(cli(root, interpreter, "open-app"))
    assert manual["weekly_state"] == "WEEKEND_MANUAL_OVERRIDE"
    assert manual["health"]["instance_id"] != first["instance_id"]
    assert manual["health"]["mode"] == "OBSERVE_ONLY_NO_ORDER"
    assert manual["health"]["entry_authorized"] is False
    assert output(cli(root, interpreter, "reconcile-weekend"))["weekly_state"] == "WEEKEND_MANUAL_OVERRIDE"
    output(cli(root, interpreter, "stop"))

    change_clock(root, "2026-12-07T00:00:00-05:00")
    monday = output(cli(root, interpreter, "start"))
    assert monday["weekly_state"] == "NORMAL"
    assert monday["health"]["instance_id"] != manual["health"]["instance_id"]


def test_foreign_listener_is_preserved(isolated_supervisor):
    root, interpreter, port = isolated_supervisor
    with socket.socket() as foreign:
        foreign.bind(("127.0.0.1", port))
        foreign.listen()
        result = output(cli(root, interpreter, "open-app"), ok=False)
        assert "ocupado por otro proceso" in result["error"]
        change_clock(root, "2026-12-04T15:00:00-05:00")
        result = output(cli(root, interpreter, "reconcile-weekend"), ok=False)
        assert result["status"]["port_8766_open"] is True
        with socket.create_connection(("127.0.0.1", port), timeout=2):
            pass


def test_worker_recovers_after_unexpected_exit_in_normal_period(isolated_supervisor):
    root, interpreter, _port = isolated_supervisor
    first = output(cli(root, interpreter, "open-app"))["health"]
    (root / "simulate-worker-crash").touch()
    deadline = time.monotonic() + 25
    latest = {}
    while time.monotonic() < deadline:
        status = output(cli(root, interpreter, "status"))["status"]
        latest = status.get("http_health") or {}
        if status["worker_ready"] and latest.get("instance_id") != first["instance_id"]:
            break
        time.sleep(0.2)
    assert latest.get("instance_id") and latest["instance_id"] != first["instance_id"]
    events = [
        json.loads(line)
        for line in (root / "runtime" / "ict3-server-lifecycle" / "supervisor.log").read_text().splitlines()
    ]
    assert any(event["event"] == "worker_crashed" and event["exit_code"] == 7 for event in events)
    assert json.loads((root / "data" / "checkpoint.json").read_text()) == {"checkpoint": 42}
