import pytest
import server_lifecycle as lifecycle

@pytest.mark.parametrize("action", ["OPEN-APP", "RESTART", "RELOAD"])
def test_open_circuit_blocks_non_recovery_start_paths(tmp_path, action, monkeypatch):
    supervisor = lifecycle.LifecycleSupervisor(tmp_path)
    supervisor.state = "CIRCUIT_OPEN"
    monkeypatch.setattr(supervisor, "_start_worker", lambda: pytest.fail("must not start"))
    monkeypatch.setattr(supervisor, "_restart_worker", lambda **kw: pytest.fail("must not restart"))
    result = supervisor._handle(action)
    assert result["ok"] is False
    assert result["state"] == "CIRCUIT_OPEN"

