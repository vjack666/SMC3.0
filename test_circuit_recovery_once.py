import json
import pytest
import server_lifecycle as lifecycle

HEALTHY = {
    "status": "HEALTHY", "mode": "OBSERVE_ONLY_NO_ORDER",
    "entry_authorized": False, "mt5": {"connected": True},
    "engine": {"state": "LIVE"}, "frontend_ready": True,
    "catalog": {"state": "CURRENT", "supported_count": 33},
}

def open_supervisor(root):
    supervisor = lifecycle.LifecycleSupervisor(root)
    supervisor.state = "CIRCUIT_OPEN"
    supervisor.error = "manual review"
    supervisor.circuit_recovery_attempted = False
    supervisor._persist_circuit_state("OPEN", reason=supervisor.error)
    return supervisor

def test_open_circuit_survives_supervisor_reconstruction(tmp_path):
    open_supervisor(tmp_path)
    second = lifecycle.LifecycleSupervisor(tmp_path)
    assert second.state == "CIRCUIT_OPEN"
    assert second.error == "manual review"
    assert second.circuit_recovery_attempted is False

def test_recovery_releases_only_after_complete_read_only_health(tmp_path, monkeypatch):
    supervisor = open_supervisor(tmp_path)
    monkeypatch.setattr(lifecycle, "_port_open", lambda: False)
    monkeypatch.setattr(supervisor, "_start_worker", lambda: HEALTHY)
    result = supervisor._handle("RECOVER-ONCE")
    assert result["ok"] is True
    assert supervisor.state == "RUNNING"
    stored = json.loads(supervisor.circuit_path.read_text(encoding="utf-8"))
    assert stored["state"] == "RELEASED"
    assert stored["recovery_health"]["entry_authorized"] is False
    assert stored["recovery_health"]["mt5_connected"] is True

def test_failed_health_consumes_only_attempt_and_keeps_circuit(tmp_path, monkeypatch):
    supervisor = open_supervisor(tmp_path)
    monkeypatch.setattr(lifecycle, "_port_open", lambda: False)
    starts = []
    monkeypatch.setattr(supervisor, "_start_worker", lambda: starts.append(1) or {**HEALTHY, "status": "DEGRADED"})
    result = supervisor._handle("RECOVER-ONCE")
    assert result["ok"] is False
    assert supervisor.state == "CIRCUIT_OPEN"
    assert supervisor.circuit_recovery_attempted is True
    stored = json.loads(supervisor.circuit_path.read_text(encoding="utf-8"))
    assert stored["state"] == "OPEN" and stored["recovery_attempted"] is True
    assert supervisor._handle("RECOVER-ONCE")["ok"] is False
    assert len(starts) == 1

@pytest.mark.parametrize("action", ["RECOVER-ONCE", "START"])
def test_recovery_cannot_override_weekend(tmp_path, monkeypatch, action):
    supervisor = open_supervisor(tmp_path)
    monkeypatch.setattr(supervisor, "_weekly_state", lambda: lifecycle.WEEKEND_SHUTDOWN)
    monkeypatch.setattr(lifecycle, "_port_open", lambda: False)
    monkeypatch.setattr(supervisor, "_start_worker", lambda: pytest.fail("must not start"))
    assert supervisor._handle(action)["ok"] is False
    assert supervisor.state == "CIRCUIT_OPEN"

def test_invalid_persistent_state_fails_closed(tmp_path):
    supervisor = lifecycle.LifecycleSupervisor(tmp_path)
    supervisor.circuit_path.parent.mkdir(parents=True, exist_ok=True)
    supervisor.circuit_path.write_text("not-json", encoding="utf-8")
    recovered = lifecycle.LifecycleSupervisor(tmp_path)
    assert recovered.state == "CIRCUIT_OPEN_STATE_INVALID"
    assert recovered.circuit_recovery_attempted is True

def test_scheduled_start_uses_same_bounded_recovery(tmp_path, monkeypatch):
    supervisor = open_supervisor(tmp_path)
    monkeypatch.setattr(lifecycle, "_port_open", lambda: False)
    monkeypatch.setattr(supervisor, "_start_worker", lambda: HEALTHY)
    result = supervisor._handle("START")
    assert result["ok"] is True
    assert supervisor.state == "RUNNING"
    assert result["circuit"] == "RELEASED"
