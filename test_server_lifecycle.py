import hashlib
import json
import os
from pathlib import Path
import subprocess
import threading
import time
from unittest.mock import Mock
import uuid
import zipfile

import pytest

import server_lifecycle as lifecycle


@pytest.fixture
def lifecycle_case():
    root = Path.cwd() / (".ict3-lifecycle-case-" + uuid.uuid4().hex)
    root.mkdir()
    try:
        yield root
    finally:
        entries = sorted(root.rglob("*"), key=lambda path: len(path.parts), reverse=True)
        for entry in entries:
            if entry.is_file() or entry.is_symlink():
                entry.unlink()
            elif entry.is_dir():
                entry.rmdir()
        root.rmdir()


def test_lifecycle_operations_are_a_fixed_allowlist():
    assert lifecycle.ALLOWED == {
        "START", "STOP", "RESTART", "STATUS", "HEALTH", "RELOAD",
        "OPEN-APP", "RECONCILE-WEEKEND", "RECOVER-ONCE",
    }
    with pytest.raises(ValueError):
        lifecycle.signed_request("EXEC", b"x" * 32)


def test_required_supervisor_entrypoints_are_present():
    expected = {
        "server_lifecycle.py",
        "ict3_weekend.py",
        "tools/ict3_open_app.py",
        "tools/monitor_8766.pyw",
        "tools/run_ict3_supervisor.py",
        "tools/register_ict3_supervisor.ps1",
    }
    assert {path.relative_to(lifecycle.ROOT).as_posix()
            for name in expected
            for path in [lifecycle.ROOT / name]} == expected
    assert all((lifecycle.ROOT / name).is_file() for name in expected)


def test_existing_unsupervised_worker_is_never_replaced(monkeypatch):
    offline = {
        "supervisor_identity_state": "NO_SUPERVISOR_PID",
        "worker_identity_state": "PRESENT_UNSUPERVISED",
        "port_8766_open": True,
    }
    monkeypatch.setattr(lifecycle, "offline_status", lambda _root: offline)
    monkeypatch.setattr(lifecycle, "_check_environment", lambda _root: None)
    spawn = Mock(side_effect=AssertionError("must not start a duplicate supervisor"))
    monkeypatch.setattr(lifecycle.subprocess, "Popen", spawn)
    with pytest.raises(RuntimeError, match="sin su supervisor"):
        lifecycle._start_supervisor()
    spawn.assert_not_called()


@pytest.mark.parametrize("executable", ["python.exe", "pythonw.exe"])
def test_supervisor_accepts_console_or_windowless_project_python(
        lifecycle_case, monkeypatch, executable):
    data = lifecycle_case / "data"
    data.mkdir()
    (data / "cuenta.json").write_text("{}", encoding="utf-8")
    expected = lifecycle_case / ".venv" / "Scripts" / executable
    monkeypatch.setattr(lifecycle.sys, "executable", str(expected))
    monkeypatch.setattr(lifecycle.importlib.util, "find_spec", lambda _name: object())
    lifecycle._check_environment(lifecycle_case)


def test_windowless_supervisor_logs_startup_exception(lifecycle_case, monkeypatch):
    log_file = lifecycle_case / "supervisor.log"

    def fail_start(_self):
        raise RuntimeError("controlled startup failure")

    monkeypatch.setattr(lifecycle, "ROOT", lifecycle_case)
    monkeypatch.setattr(lifecycle, "LOG_FILE", log_file)
    monkeypatch.setattr(lifecycle, "weekend_period", lambda: None)
    monkeypatch.setattr(lifecycle.LifecycleSupervisor, "run", fail_start)

    assert lifecycle.main(["supervisor"]) == 1
    event = json.loads(log_file.read_text(encoding="utf-8").splitlines()[-1])
    assert event["event"] == "supervisor_startup_failed"
    assert event["error"] == "controlled startup failure"
    assert "RuntimeError" in event["traceback"]


def test_named_pipe_acl_is_explicitly_current_user_only():
    sddl = lifecycle.named_pipe_sddl("S-1-5-21-100-200-300-1001")
    assert sddl.startswith("D:P")
    assert "(A;;GA;;;S-1-5-21-100-200-300-1001)" in sddl
    assert "(A;;GA;;;SY)" in sddl and "(A;;GA;;;BA)" in sddl
    assert "WD" not in sddl and "AU" not in sddl and "AN" not in sddl
    with pytest.raises(ValueError):
        lifecycle.named_pipe_sddl("Everyone")


def test_authenticated_request_rejects_replay_and_tampering():
    key = b"k" * 32
    raw = lifecycle.signed_request("RESTART", key, now=1000, nonce="a" * 32)
    nonces = set()
    assert lifecycle.verify_request(raw, key, nonces, now=1001) == "RESTART"
    with pytest.raises(ValueError, match="expiró o ya fue procesada"):
        lifecycle.verify_request(raw, key, nonces, now=1001)

    tampered = json.loads(lifecycle.signed_request("STOP", key, now=1000, nonce="b" * 32))
    tampered["action"] = "RELOAD"
    with pytest.raises(PermissionError, match="Autenticación IPC inválida"):
        lifecycle.verify_request(json.dumps(tampered).encode(), key, set(), now=1000)


def test_authenticated_request_rejects_expired_message():
    raw = lifecycle.signed_request("STATUS", b"k" * 32, now=1000, nonce="c" * 32)
    with pytest.raises(ValueError, match="expiró"):
        lifecycle.verify_request(raw, b"k" * 32, set(), now=1031)


def test_restart_circuit_opens_after_three_recent_crashes_and_resets_after_stability():
    crashes, opened = lifecycle.record_crash([], 100.0, 1.0)
    assert not opened
    crashes, opened = lifecycle.record_crash(crashes, 105.0, 2.0)
    assert not opened
    crashes, opened = lifecycle.record_crash(crashes, 110.0, 2.0)
    assert opened
    crashes, opened = lifecycle.record_crash(crashes, 120.0, lifecycle.STABLE_UPTIME_SECONDS)
    assert not opened and crashes == [120.0]


def _make_source_tree(root: Path):
    root.mkdir(parents=True, exist_ok=True)
    (root / "data").mkdir()
    (root / "motor_smc").mkdir()
    (root / "smc.py").write_text("version = 'old'\n", encoding="utf-8")
    (root / "diario.py").write_text("state = True\n", encoding="utf-8")
    (root / "ict.py").write_text("mode = 'observe'\n", encoding="utf-8")
    (root / "watchlist.py").write_text("entry_authorized = False\n", encoding="utf-8")
    (root / "server_lifecycle.py").write_text("# manager\n", encoding="utf-8")
    (root / "test_fake.py").write_text("# excluded test\n", encoding="utf-8")
    (root / "motor_smc" / "servicio.py").write_text("version = 'old'\n", encoding="utf-8")


def test_source_revision_changes_when_application_source_changes(lifecycle_case):
    _make_source_tree(lifecycle_case)
    before = lifecycle.source_revision(lifecycle_case)
    (lifecycle_case / "test_fake.py").write_text("# still excluded\n", encoding="utf-8")
    assert lifecycle.source_revision(lifecycle_case) == before
    (lifecycle_case / "motor_smc" / "servicio.py").write_text("version = 'new'\n", encoding="utf-8")
    assert lifecycle.source_revision(lifecycle_case) != before


def test_source_revision_and_archive_cover_frontend_and_lifecycle_tools(lifecycle_case):
    _make_source_tree(lifecycle_case)
    (lifecycle_case / "index.html").write_text("<title>old</title>", encoding="utf-8")
    (lifecycle_case / "app.js").write_text("const version = 1;\n", encoding="utf-8")
    (lifecycle_case / "tools").mkdir()
    tool = lifecycle_case / "tools" / "ict3_open_app.py"
    tool.write_text("VERSION = 1\n", encoding="utf-8")
    launcher = lifecycle_case / "abrir-smc.cmd"
    launcher.write_text("pythonw.exe tools\\ict3_open_app.py\n", encoding="utf-8")
    before = lifecycle.source_revision(lifecycle_case)
    archived = lifecycle.archive_source_set(lifecycle_case)
    with zipfile.ZipFile(archived["path"]) as archive:
        names = set(archive.namelist())
    assert {"index.html", "app.js", "abrir-smc.cmd", "tools/ict3_open_app.py"} <= names

    (lifecycle_case / "index.html").write_text("<title>new</title>", encoding="utf-8")
    tool.write_text("VERSION = 2\n", encoding="utf-8")
    lifecycle.restore_source_set(
        lifecycle_case, Path(archived["path"]), archived["source_revision"])
    assert lifecycle.source_revision(lifecycle_case) == before
    assert tool.read_text(encoding="utf-8") == "VERSION = 1\n"
    assert (lifecycle_case / "index.html").read_text(encoding="utf-8") == "<title>old</title>"


def test_source_archive_restores_exact_previous_files_without_data_or_tests(lifecycle_case):
    _make_source_tree(lifecycle_case)
    config = lifecycle_case / "data" / "cuenta.json"
    config.write_text('{"credential":"do-not-copy"}\n', encoding="utf-8")
    expected_revision = lifecycle.source_revision(lifecycle_case)
    archived = lifecycle.archive_source_set(lifecycle_case)
    release = Path(archived["path"])
    assert archived["source_revision"] == expected_revision
    with zipfile.ZipFile(release) as archive:
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
    names = {entry["path"] for entry in manifest["files"]}
    assert "test_fake.py" not in names
    assert "data/cuenta.json" not in names

    (lifecycle_case / "smc.py").write_text("version = 'candidate'\n", encoding="utf-8")
    (lifecycle_case / "motor_smc" / "servicio.py").write_text("version = 'candidate'\n", encoding="utf-8")
    lifecycle.restore_source_set(lifecycle_case, release, expected_revision)
    assert lifecycle.source_revision(lifecycle_case) == expected_revision
    assert (lifecycle_case / "smc.py").read_text(encoding="utf-8") == "version = 'old'\n"
    assert config.read_text(encoding="utf-8") == '{"credential":"do-not-copy"}\n'


def test_restore_rejects_traversal_or_corrupt_release(lifecycle_case):
    _make_source_tree(lifecycle_case)
    archived = lifecycle.archive_source_set(lifecycle_case)
    release = Path(archived["path"])
    with zipfile.ZipFile(release) as archive:
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
    manifest["files"][0]["path"] = "../cuenta.json"
    replacement = release.with_suffix(".corrupt.zip")
    with zipfile.ZipFile(replacement, "w") as archive:
        archive.writestr("../cuenta.json", b"bad")
        archive.writestr("manifest.json", json.dumps(manifest))
    replacement.replace(release)
    with pytest.raises(ValueError, match="ruta fuera"):
        lifecycle.restore_source_set(lifecycle_case, release, archived["source_revision"])


def test_state_backup_is_lossless_and_does_not_copy_credentials(lifecycle_case):
    _make_source_tree(lifecycle_case)
    state = lifecycle_case / "data" / "ict3-monitor-state.json"
    notifications = lifecycle_case / "data" / "avisos-motor.json"
    credentials = lifecycle_case / "data" / "cuenta.json"
    state_bytes = b'{"radar_cutoff":123}\r\n'
    notification_bytes = b'{"keys":["event-1"]}\n'
    state.write_bytes(state_bytes)
    notifications.write_bytes(notification_bytes)
    scoped = lifecycle_case / "data" / "by-account" / "fixture" / state.name
    scoped.parent.mkdir(parents=True)
    scoped.write_bytes(b'{"radar_cutoff":456}')
    credentials.write_text('{"login":"private"}', encoding="utf-8")
    backup = lifecycle.snapshot_state(lifecycle_case)
    backup_dir = Path(backup["path"])
    assert (backup_dir / state.name).read_bytes() == state_bytes
    assert (backup_dir / notifications.name).read_bytes() == notification_bytes
    assert (backup_dir / "by-account" / "fixture" / state.name).read_bytes() == scoped.read_bytes()
    assert not (backup_dir / credentials.name).exists()
    assert state.read_bytes() == state_bytes
    assert notifications.read_bytes() == notification_bytes
    assert backup_dir.is_relative_to(lifecycle.private_directory(lifecycle_case))


def test_private_runtime_paths_are_isolated_from_legacy_data(lifecycle_case):
    runtime = lifecycle.private_directory(lifecycle_case)
    legacy = lifecycle.legacy_private_directory(lifecycle_case)
    assert runtime == lifecycle_case / "runtime" / "ict3-server-lifecycle"
    assert legacy == lifecycle_case / "data" / "server-lifecycle"
    assert runtime != legacy


def test_existing_legacy_key_is_reused_without_copy_or_acl_rewrite(
        lifecycle_case, monkeypatch):
    legacy = lifecycle.legacy_private_directory(lifecycle_case)
    legacy.mkdir(parents=True)
    key = b"k" * 32
    (legacy / "control.key").write_bytes(key)
    acl_checks = Mock(return_value=True)
    monkeypatch.setattr(lifecycle, "_private_acl_is_safe", acl_checks)
    monkeypatch.setattr(lifecycle, "_current_user_sid", lambda: "S-1-5-21-100")
    monkeypatch.setattr(lifecycle, "_apply_private_acl", Mock())

    assert lifecycle._ensure_key(lifecycle_case) == key
    assert lifecycle._load_key(lifecycle_case) == key
    assert not (lifecycle.private_directory(lifecycle_case) / "control.key").exists()
    acl_checks.assert_called_once_with(legacy / "control.key", "S-1-5-21-100",
                                      directory=False)


def test_runtime_key_takes_priority_and_legacy_status_is_readable(lifecycle_case):
    runtime = lifecycle.private_directory(lifecycle_case)
    legacy = lifecycle.legacy_private_directory(lifecycle_case)
    runtime.mkdir(parents=True)
    legacy.mkdir(parents=True)
    (runtime / "control.key").write_bytes(b"r" * 32)
    (legacy / "control.key").write_bytes(b"l" * 32)
    (legacy / "status.json").write_text(
        json.dumps({"repository": str(lifecycle_case.resolve()), "worker_pid": 4567}),
        encoding="utf-8")

    assert lifecycle._load_key(lifecycle_case) == b"r" * 32
    observed = []
    result = lifecycle.offline_status(
        lifecycle_case,
        inspector=lambda pid: observed.append(pid) or {"state": "DEAD"},
        health_reader=lambda: None, port_checker=lambda: False)
    assert result["worker_identity_state"] == "STALE_RECORD"
    assert observed == [4567]


class _FakeWorker:
    def __init__(self, *, timeout=False):
        from io import StringIO
        self.pid = 12345
        self.stdin = StringIO()
        self.returncode = None
        self.timeout = timeout
        self.terminate_called = False

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        if self.timeout:
            raise subprocess.TimeoutExpired("worker", timeout)
        self.returncode = 0
        return 0

    def terminate(self):
        self.terminate_called = True


def test_controlled_stop_sends_private_stop_and_waits(lifecycle_case):
    supervisor = lifecycle.LifecycleSupervisor(lifecycle_case)
    supervisor.private = lifecycle_case
    supervisor.status_file = lifecycle_case / "status.json"
    supervisor.log_file = lifecycle_case / "supervisor.log"
    worker = _FakeWorker()
    supervisor.worker = worker
    assert supervisor._stop_worker() is True
    assert json.loads(worker.stdin.getvalue()) == {"action": "STOP"}
    assert worker.returncode == 0
    assert supervisor.worker is None


def test_unresponsive_worker_is_never_force_terminated(lifecycle_case):
    supervisor = lifecycle.LifecycleSupervisor(lifecycle_case)
    supervisor.private = lifecycle_case
    supervisor.status_file = lifecycle_case / "status.json"
    supervisor.log_file = lifecycle_case / "supervisor.log"
    worker = _FakeWorker(timeout=True)
    supervisor.worker = worker
    assert supervisor._stop_worker() is False
    assert supervisor.state == "STOP_BLOCKED_UNRESPONSIVE"
    assert worker.terminate_called is False
    assert supervisor.worker is worker


def test_status_metadata_records_process_identity_and_safe_revision(lifecycle_case):
    supervisor = lifecycle.LifecycleSupervisor(lifecycle_case)
    supervisor.private = lifecycle_case
    supervisor.status_file = lifecycle_case / "status.json"
    supervisor.supervisor_process_created_at = "2026-12-01T17:00:00Z"
    supervisor.worker_process_created_at = "2026-12-01T17:01:00Z"
    supervisor.worker = _FakeWorker()
    status = supervisor._write_status()
    assert status["supervisor_pid"] == os.getpid()
    assert status["supervisor_process_created_at_utc"] == "2026-12-01T17:00:00Z"
    assert status["worker_pid"] == 12345
    assert status["worker_process_created_at_utc"] == "2026-12-01T17:01:00Z"
    assert status["worker_executable"].endswith("python.exe")
    assert status["repository"] == str(lifecycle_case.resolve())
    assert status["active_application_revision"].startswith("sha256:")
    assert status["worker_command"][-2:] == ["serve", "--managed"]
    assert status["mode"] == "OBSERVE_ONLY_NO_ORDER"
    assert status["entry_authorized"] is False


def test_automatic_start_and_restart_are_blocked_during_weekend(lifecycle_case, monkeypatch):
    monkeypatch.setattr(lifecycle, "weekend_period", lambda: "2026-12-04")
    supervisor = lifecycle.LifecycleSupervisor(lifecycle_case)
    monkeypatch.setattr(supervisor, "_start_worker", lambda: pytest.fail("Started during weekend"))
    monkeypatch.setattr(supervisor, "_restart_worker", lambda **kw: pytest.fail("Restarted during weekend"))
    for action in ("START", "RESTART", "RELOAD"):
        response = supervisor._handle(action)
        assert response["ok"] is False
        assert response["weekly_state"] == lifecycle.WEEKEND_SHUTDOWN


def test_explicit_open_overrides_current_weekend_only(lifecycle_case, monkeypatch):
    period = "2026-12-04"
    monkeypatch.setattr(lifecycle, "weekend_period", lambda: period)
    supervisor = lifecycle.LifecycleSupervisor(lifecycle_case)
    monkeypatch.setattr(supervisor, "_start_worker", lambda: {"instance_id": "fixture"})
    response = supervisor._handle("OPEN-APP")
    assert response["ok"] is True
    assert response["weekly_state"] == lifecycle.WEEKEND_OVERRIDE
    assert supervisor._handle("RECONCILE-WEEKEND")["weekly_state"] == lifecycle.WEEKEND_OVERRIDE
    period = None
    assert supervisor._weekly_state() == "NORMAL"
    period = "2026-12-11"
    assert supervisor._weekly_state() == lifecycle.WEEKEND_SHUTDOWN


def test_scheduled_stop_records_verified_exit(lifecycle_case, monkeypatch):
    monkeypatch.setattr(lifecycle, "weekend_period", lambda: "2026-12-04")
    monkeypatch.setattr(lifecycle, "_port_open", lambda: False)
    supervisor = lifecycle.LifecycleSupervisor(lifecycle_case)
    worker = _FakeWorker()
    supervisor.worker = worker
    response = supervisor._handle("RECONCILE-WEEKEND")
    assert response["ok"] is True
    assert supervisor.stop_requested.is_set()
    assert json.loads(worker.stdin.getvalue()) == {
        "action": "STOP", "reason": lifecycle.WEEKEND_SHUTDOWN,
    }
    status = json.loads(supervisor.status_file.read_text(encoding="utf-8"))
    assert status["last_shutdown_reason"] == lifecycle.WEEKEND_SHUTDOWN
    assert status["worker_pid"] is None
    assert worker.terminate_called is False


def test_scheduled_stop_retains_owned_worker_until_exit(lifecycle_case, monkeypatch):
    monkeypatch.setattr(lifecycle, "weekend_period", lambda: "2026-12-04")
    monkeypatch.setattr(lifecycle, "_port_open", lambda: False)
    supervisor = lifecycle.LifecycleSupervisor(lifecycle_case)
    worker = _FakeWorker(timeout=True)
    supervisor.worker = worker
    response = supervisor._handle("RECONCILE-WEEKEND")
    assert response["ok"] is False
    assert supervisor.worker is worker
    assert supervisor.shutdown_pending
    assert supervisor.stop_after_drain
    assert not worker.terminate_called
    assert supervisor._handle("RECONCILE-WEEKEND")["ok"] is False
    worker.returncode = 0
    assert supervisor._finish_stop(worker)
    assert supervisor.last_shutdown_reason == lifecycle.WEEKEND_SHUTDOWN


@pytest.mark.parametrize(("exit_code", "listener_open"), [(1, False), (0, True)])
def test_scheduled_stop_reports_unverified_exit(lifecycle_case, monkeypatch, exit_code, listener_open):
    monkeypatch.setattr(lifecycle, "weekend_period", lambda: "2026-12-04")
    monkeypatch.setattr(lifecycle, "_port_open", lambda: listener_open)
    supervisor = lifecycle.LifecycleSupervisor(lifecycle_case)
    worker = _FakeWorker()
    worker.returncode = exit_code
    supervisor.worker = worker
    response = supervisor._handle("RECONCILE-WEEKEND")
    assert response["ok"] is False
    assert response["state"] == "STOP_VERIFICATION_FAILED"
    assert supervisor.last_shutdown_reason is None
    assert not worker.terminate_called


def test_health_rejects_stalled_engine_and_foreign_listener(lifecycle_case, monkeypatch):
    health = {"pid": 123, "instance_id": "expected", "source_revision": "rev",
              "repository": str(lifecycle_case.resolve()), "mode": "OBSERVE_ONLY_NO_ORDER",
              "entry_authorized": False, "status": "HEALTHY", "engine": {"state": "LIVE"},
              "frontend_ready": True, "mt5_connected": False}
    monkeypatch.setattr(lifecycle, "_listener_pid", lambda: 123)
    monkeypatch.setattr(lifecycle, "_is_worker_process", lambda pid, wrapper: (pid, wrapper) == (123, 456))

    def readiness(**changes):
        return lifecycle._managed_health_ready({**health, **changes}, "rev", lifecycle_case,
                                               456, "expected")

    assert not readiness()
    assert readiness(mt5_connected=True)
    assert not readiness(engine={"state": "STALLED"})
    assert not readiness(status="DEGRADED")
    assert not readiness(mt5_connected=False)
    assert not readiness(instance_id="other")
    assert not readiness(frontend_ready=False)
    monkeypatch.setattr(lifecycle, "_listener_pid", lambda: 321)
    assert not readiness()


def test_reload_restores_previous_release_when_candidate_fails(lifecycle_case, monkeypatch):
    supervisor = lifecycle.LifecycleSupervisor(lifecycle_case)
    supervisor.private = lifecycle_case / "data" / "server-lifecycle"
    supervisor.status_file = supervisor.private / "status.json"
    supervisor.log_file = supervisor.private / "supervisor.log"
    supervisor.private.mkdir(parents=True)
    supervisor.revision = "previous-revision"
    supervisor.known_good = {"path": str(supervisor.private / "releases" / "previous.zip")}
    monkeypatch.setattr(lifecycle, "snapshot_state", lambda _root: {"path": "state-backup"})
    monkeypatch.setattr(supervisor, "_predeploy_checks", lambda: setattr(
        supervisor, "revision", "candidate-revision"))
    monkeypatch.setattr(supervisor, "_stop_worker", lambda: True)
    monkeypatch.setattr(lifecycle, "source_revision", lambda _root: "candidate-revision")
    restore = Mock()
    monkeypatch.setattr(lifecycle, "restore_source_set", restore)
    start = Mock(side_effect=[RuntimeError("candidate health failed"),
                              {"status": "HEALTHY"}])
    monkeypatch.setattr(supervisor, "_start_worker", start)

    result = supervisor._restart_worker(reload_code=True)

    assert result["rolled_back"] is True
    assert "Candidato rechazado" in result["error"]
    assert "previous-revision" in result["error"]
    restore.assert_called_once_with(
        lifecycle_case.resolve(), Path(supervisor.known_good["path"]), "previous-revision")
    assert start.call_count == 2
    assert supervisor.revision == "previous-revision"
    assert supervisor.state == "RUNNING_ROLLED_BACK"


def test_persistent_stalled_worker_gets_one_controlled_restart(lifecycle_case, monkeypatch):
    supervisor = lifecycle.LifecycleSupervisor(lifecycle_case)
    supervisor.private = lifecycle_case
    supervisor.status_file = lifecycle_case / "status.json"
    supervisor.log_file = lifecycle_case / "supervisor.log"
    supervisor.worker = _FakeWorker()
    supervisor.worker_started_monotonic = 50
    supervisor.worker_instance_id = "fixture-instance"
    health = {
        "pid": 12345,
        "instance_id": "fixture-instance",
        "repository": str(lifecycle_case.resolve()),
        "source_revision": supervisor.revision,
        "mode": "OBSERVE_ONLY_NO_ORDER",
        "entry_authorized": False,
        "frontend_ready": True,
        "engine": {"state": "STALLED"},
        "status": "DEGRADED",
        "mt5_connected": None,
    }
    monkeypatch.setattr(lifecycle, "_health", lambda: health)
    monkeypatch.setattr(
        lifecycle, "_managed_health_ready",
        lambda *_args, **_kwargs: True,
    )
    first = supervisor._poll_worker_health(100)
    assert first == {"state": "WAITING", "issue": "ENGINE_NOT_LIVE"}
    persistent = supervisor._poll_worker_health(
        100 + lifecycle.HEALTH_POLL_SECONDS + lifecycle.HEALTH_FAILURE_GRACE_SECONDS)
    assert persistent == {"state": "PERSISTENT", "issue": "ENGINE_NOT_LIVE"}
    restart = Mock(return_value=health)
    monkeypatch.setattr(supervisor, "_restart_worker", restart)
    recovered = supervisor._recover_unhealthy_worker(
        persistent["issue"], 100 + lifecycle.HEALTH_POLL_SECONDS
        + lifecycle.HEALTH_FAILURE_GRACE_SECONDS)
    assert recovered["state"] == "RECOVERED"
    restart.assert_called_once_with()
    assert supervisor.restart_count == 1


def test_offline_status_marks_dead_worker_record_stale_without_signaling(lifecycle_case):
    status_dir = lifecycle_case / "data" / "server-lifecycle"
    status_dir.mkdir(parents=True)
    stored = {
        "repository": str(lifecycle_case.resolve()),
        "worker_pid": 4567,
        "worker_executable": "C:\\Python\\python.exe",
        "worker_process_created_at_utc": "2026-12-01T17:01:00Z",
    }
    (status_dir / "status.json").write_text(json.dumps(stored), encoding="utf-8")
    observed = []

    def inspect(pid):
        observed.append(pid)
        return {"state": "DEAD", "reason": "process_not_found"}

    result = lifecycle.offline_status(
        lifecycle_case, inspector=inspect, health_reader=lambda: None,
        port_checker=lambda: False)
    assert result["worker_identity_state"] == "STALE_RECORD"
    assert observed == [4567]
    assert result["port_8766_open"] is False


@pytest.mark.skipif(
    os.name != "nt" or os.environ.get("ICT3_LIFECYCLE_LIVE_IPC") != "1",
    reason="live named-pipe connect test requires an explicitly authorized Windows user session",
)
def test_windows_named_pipe_roundtrip_uses_current_user_acl(lifecycle_case):
    sid = lifecycle._current_user_sid()
    lifecycle._ensure_key(lifecycle_case)
    supervisor = lifecycle.LifecycleSupervisor(lifecycle_case)
    server = threading.Thread(target=supervisor._serve_pipe, args=(sid,), daemon=True)
    server.start()
    expected = {"ok": True, "status": {"state": "fixture"}}
    results = []

    def client():
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            try:
                results.append(lifecycle.request("STATUS", lifecycle_case, timeout_ms=300,
                                                 response_timeout=2))
                return
            except OSError as exc:
                if getattr(exc, "winerror", None) != 2:  # ERROR_FILE_NOT_FOUND
                    results.append(exc)
                    return
                time.sleep(0.05)

    caller = threading.Thread(target=client, daemon=True)
    caller.start()
    job = supervisor.requests.get(timeout=3)
    assert job["action"] == "STATUS"
    supervisor.stop_requested.set()
    job["response"] = expected
    job["event"].set()
    caller.join(timeout=3)
    server.join(timeout=3)
    assert not caller.is_alive() and not server.is_alive()
    assert results == [expected]


@pytest.mark.skipif(
    os.name != "nt" or os.environ.get("ICT3_LIFECYCLE_LIVE_IPC") != "1",
    reason="isolated managed child check requires Windows",
)
def test_windows_managed_child_starts_reuses_and_stops_on_ephemeral_port(lifecycle_case, monkeypatch):
    import socket
    import sys

    with socket.socket() as probe:
        probe.bind((lifecycle.HOST, 0))
        port = probe.getsockname()[1]
    listener_pid = lifecycle._listener_pid
    monkeypatch.setattr(lifecycle, "PORT", port)
    monkeypatch.setattr(lifecycle, "_listener_pid", lambda host=lifecycle.HOST, port=port: listener_pid(host, port))
    monkeypatch.setattr(lifecycle, "_check_environment", lambda root: None)
    period = None
    monkeypatch.setattr(lifecycle, "weekend_period", lambda: period)
    (lifecycle_case / "smc.py").write_text(
        """import http.server
import json
import os
from pathlib import Path
import sys
from threading import Thread

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        stalled = Path(os.environ['ICT3_TEST_STALL_FILE']).exists()
        body = json.dumps({
            'pid': os.getpid(), 'instance_id': os.environ['ICT3_INSTANCE_ID'],
            'repository': str(Path.cwd()), 'source_revision': os.environ['ICT3_TEST_REVISION'],
            'status': 'DEGRADED' if stalled else 'HEALTHY', 'mt5_connected': not stalled,
            'mode': 'OBSERVE_ONLY_NO_ORDER', 'entry_authorized': False,
            'frontend_ready': True, 'engine': {'state': 'STALLED' if stalled else 'LIVE'},
        }).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

with http.server.HTTPServer(('127.0.0.1', int(os.environ['ICT3_TEST_PORT'])), Handler) as server:
    runner = Thread(target=server.serve_forever)
    runner.start()
    for line in sys.stdin:
        if json.loads(line)['action'] == 'STOP':
            break
    server.shutdown()
    runner.join()
""", encoding="utf-8")
    supervisor = lifecycle.LifecycleSupervisor(lifecycle_case)
    supervisor.private.mkdir(parents=True)
    supervisor.python = Path(sys.executable)
    monkeypatch.setenv("ICT3_TEST_REVISION", supervisor.revision)
    monkeypatch.setenv("ICT3_TEST_PORT", str(port))
    stall_file = lifecycle_case / "stall-worker"
    monkeypatch.setenv("ICT3_TEST_STALL_FILE", str(stall_file))
    try:
        started = supervisor._handle("OPEN-APP")
        opened = supervisor._handle("OPEN-APP")
        assert started["ok"] and opened["ok"] and opened["already_running"]
        assert started["health"]["instance_id"] == opened["health"]["instance_id"]
        assert opened["health"]["pid"] == listener_pid(port=port)
        first_instance_id = opened["health"]["instance_id"]
        stall_file.touch()
        first = supervisor._poll_worker_health(100)
        assert first == {"state": "WAITING", "issue": "HEALTH_IDENTITY_MISMATCH"}
        persistent = supervisor._poll_worker_health(
            100 + lifecycle.HEALTH_POLL_SECONDS + lifecycle.HEALTH_FAILURE_GRACE_SECONDS)
        assert persistent == {"state": "PERSISTENT", "issue": "HEALTH_IDENTITY_MISMATCH"}
        stall_file.unlink()
        recovered = supervisor._recover_unhealthy_worker(
            persistent["issue"], 100 + lifecycle.HEALTH_POLL_SECONDS
            + lifecycle.HEALTH_FAILURE_GRACE_SECONDS)
        assert recovered["state"] == "RECOVERED"
        assert recovered["health"]["status"] == "HEALTHY"
        assert recovered["health"]["instance_id"] != first_instance_id
        assert recovered["health"]["pid"] == listener_pid(port=port)
        assert supervisor.restart_count == 1
        period = "2026-12-04"
        result = supervisor._handle("RECONCILE-WEEKEND")
        assert result["ok"] and result["reason"] == lifecycle.WEEKEND_SHUTDOWN
        assert listener_pid(port=port) is None
    finally:
        if supervisor.worker is not None:
            supervisor._stop_worker()


@pytest.mark.skipif(os.name != "nt", reason="SDDL validation uses the Windows security API")
def test_windows_named_pipe_sddl_is_accepted_by_security_api():
    import ctypes
    from ctypes import wintypes

    descriptor = wintypes.LPVOID()
    convert = ctypes.windll.advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW
    convert.argtypes = [wintypes.LPCWSTR, wintypes.DWORD,
                        ctypes.POINTER(wintypes.LPVOID), ctypes.POINTER(wintypes.DWORD)]
    convert.restype = wintypes.BOOL
    assert convert(lifecycle.named_pipe_sddl(lifecycle._current_user_sid()), 1,
                   ctypes.byref(descriptor), None)
    ctypes.windll.kernel32.LocalFree(descriptor)


@pytest.mark.skipif(os.name != "nt", reason="process creation time uses the Windows process API")
def test_process_creation_timestamp_comes_from_os_filetime():
    import ctypes

    handle = ctypes.windll.kernel32.GetCurrentProcess()
    created = lifecycle._process_creation_utc(handle)
    assert created and created.endswith("Z")
    assert created.startswith("20")



def test_startup_acl_protects_root_without_rewriting_historical_backups(monkeypatch):
    from types import SimpleNamespace
    from pathlib import Path

    calls = []
    def fake_run(command, **kwargs):
        calls.append(command)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(lifecycle.subprocess, "run", fake_run)
    checks = iter((False, True, False, True))
    monkeypatch.setattr(lifecycle, "_private_acl_is_safe", lambda *_args, **_kwargs: next(checks))
    lifecycle._apply_private_acl(Path("private"), "S-1-5-21-100", directory=True)
    lifecycle._apply_private_acl(Path("private/control.key"), "S-1-5-21-100", directory=False)
    root, key = calls
    assert "/T" not in root and "/C" not in root
    assert "/inheritance:r" in root and "/inheritance:r" in key
    assert "*S-1-5-21-100:(OI)(CI)F" in root and "*S-1-5-21-100:F" in key
    assert "*S-1-5-18:(OI)(CI)F" in root


def test_private_acl_accepts_existing_trusted_acl_without_rewriting(monkeypatch):
    sid = "S-1-5-21-100"
    acl = f"O:BAD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;FA;;;{sid})"
    assert lifecycle._private_acl_from_sddl(acl, sid, directory=True)
    assert not lifecycle._private_acl_from_sddl(acl + "(A;OICI;FA;;;WD)", sid, directory=True)
    assert not lifecycle._private_acl_from_sddl(acl.replace("O:BA", "O:WD"), sid, directory=True)
    assert not lifecycle._private_acl_from_sddl(acl.replace("D:PAI", "D:AI"), sid, directory=True)
    monkeypatch.setattr(lifecycle, "_private_acl_is_safe", lambda *_args, **_kwargs: True)
    run = Mock(side_effect=AssertionError("La ACL protegida debe reutilizarse."))
    monkeypatch.setattr(lifecycle.subprocess, "run", run)
    lifecycle._apply_private_acl(Path("private"), sid, directory=True)
    run.assert_not_called()
