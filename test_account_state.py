from pathlib import Path
from types import SimpleNamespace as Item
from unittest.mock import Mock

import pytest

import diario
import smc
from account_state import MONITOR_SETTINGS_FILE, STATE_SCOPE, account_state, prepare_selected_settings


def setup_feed(root):
    root.mkdir(parents=True, exist_ok=True)
    exe = root / "terminal64.exe"
    exe.touch()
    old = {"login": 123, "server": "Demo-fixture", "terminal": str(exe)}
    api = Mock(ACCOUNT_TRADE_MODE_REAL=2, ACCOUNT_TRADE_MODE_DEMO=0)
    api.initialize.return_value = True
    api.terminal_info.return_value = Item(connected=True, path=str(root))
    api.account_info.return_value = Item(login=456, server="Real-fixture", trade_mode=2)
    return old, api


def test_preparation_reads_active_identity_without_login_or_trade(tmp_path):
    old, native = setup_feed(tmp_path / "mt5")
    staged = prepare_selected_settings(old, native, "REAL")
    assert old.get("state_scope") is None
    assert staged["state_scope"] == STATE_SCOPE
    native.initialize.assert_called_once_with(old["terminal"], timeout=5000)
    native.login.assert_not_called()
    native.order_send.assert_not_called()
    native.shutdown.assert_called_once()


def test_preparation_refuses_non_real_and_closes_api(tmp_path):
    old, native = setup_feed(tmp_path / "mt5")
    native.account_info.return_value.trade_mode = 1
    with pytest.raises(RuntimeError, match="modo REAL"):
        prepare_selected_settings(old, native, "REAL")
    native.shutdown.assert_called_once()
    native.login.assert_not_called()
    native.order_send.assert_not_called()


def test_preparation_refuses_changed_identity_and_other_terminal(tmp_path):
    old, native = setup_feed(tmp_path / "mt5")
    native.terminal_info.return_value.path = str(tmp_path)
    with pytest.raises(RuntimeError, match="instalacion"):
        prepare_selected_settings(old, native, "REAL")
    native.terminal_info.return_value.path = str(tmp_path / "mt5")
    native.account_info.side_effect = [Item(login=1,server="test",trade_mode=2),
                                       Item(login=2,server="test",trade_mode=2)]
    with pytest.raises(RuntimeError, match="cambio"):
        prepare_selected_settings(old, native, "REAL")


@pytest.mark.parametrize("connected", [False, True])
def test_preparation_requires_same_connected_terminal_through_confirmation(tmp_path, connected):
    old, native = setup_feed(tmp_path / "mt5")
    initial = native.terminal_info.return_value
    # Stale account_info can still return matching identity after the terminal changes.
    new_path = tmp_path if connected else Path(initial.path)
    native.terminal_info.side_effect = [initial, Item(connected=connected, path=str(new_path))]
    with pytest.raises(RuntimeError, match="instalacion" if connected else "desconecto"):
        prepare_selected_settings(old, native, "REAL")
    native.shutdown.assert_called_once()
    native.login.assert_not_called()
    native.order_send.assert_not_called()


def test_runtime_paths_do_not_copy_any_legacy_or_other_feed_history(tmp_path, monkeypatch):
    old, native = setup_feed(tmp_path / "mt5")
    staged = prepare_selected_settings(old, native, "REAL")
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setattr(smc, "DATA", data)
    monkeypatch.setattr(diario, "DATA", data)
    monkeypatch.setattr(smc, "_BOUND_SETTINGS", None)
    monkeypatch.setattr(smc, "MARKS", smc.MARKS)
    monkeypatch.setattr(smc, "OPENINGS", smc.OPENINGS)
    legacy_journal = diario.journal_path(old)
    legacy = [legacy_journal, *(data / name for name in ("ict3-monitor-state.json",
             "avisos-motor.json", "avisos-apertura.json", "marcajes.json"))]
    for path in legacy:
        path.write_bytes(b'{"sentinel": true}')
    panel = smc.bind_runtime(staged)
    paths = account_state(data, staged)
    other = account_state(data, {**staged, "server": "another-server"})
    same_account_other_terminal = account_state(data, {**staged, "terminal":
                                                       str(tmp_path / "other" / "terminal64.exe")})
    assert panel.state_path == paths.monitor
    assert panel.notices.path == paths.motor_notices
    assert smc.OPENINGS.path == paths.opening_notices
    assert smc.MARKS == paths.chart_notes
    assert smc.local_account_metadata({}) == {"mt5_account_mode":"REAL","feed_scope":"LOCAL_ACCOUNT_ONLY"}
    toast = Mock()
    monkeypatch.setattr(smc, "notify_windows", toast)
    panel.notices.notifier("Test", "Body")
    toast.assert_called_once_with("[REAL] Test", "Body")
    assert diario.journal_path(smc.runtime_config()) == paths.journal
    assert panel.processing_checkpoints == {}
    assert len({paths.monitor, other.monitor, same_account_other_terminal.monitor}) == 3
    assert not paths.monitor.parent.exists()
    smc.runtime_config()["login"] = -1
    assert smc.runtime_config() == staged
    assert all(path.read_bytes()==b'{"sentinel": true}' for path in legacy)


def test_two_demo_accounts_on_same_server_have_separate_local_state(tmp_path, monkeypatch):
    old, native = setup_feed(tmp_path / "mt5")
    native.account_info.return_value.trade_mode = native.ACCOUNT_TRADE_MODE_DEMO
    prior_demo = prepare_selected_settings(old, native, "DEMO")
    native.account_info.return_value.login += 1
    active_demo = prepare_selected_settings(old, native, "DEMO")
    previous = account_state(tmp_path, prior_demo)
    active = account_state(tmp_path, active_demo)
    assert all(
        getattr(previous, field).parent != getattr(active, field).parent
        for field in ("journal", "monitor", "opening_notices", "motor_notices", "chart_notes")
    )
    assert not previous.monitor.parent.exists()
    assert not active.monitor.parent.exists()
    monkeypatch.setattr(diario, "mt5", native)
    with pytest.raises(RuntimeError, match="no coincide"):
        diario.verify_account(prior_demo)
    native.order_send.assert_not_called()


def test_scoped_mt5_runtime_refuses_mismatch_and_demo(tmp_path, monkeypatch):
    old, native = setup_feed(tmp_path / "mt5")
    staged = prepare_selected_settings(old, native, "REAL")
    monkeypatch.setattr(diario, "mt5", native)
    assert diario.verify_account(staged).trade_mode == 2
    native.account_info.return_value.trade_mode = 0
    with pytest.raises(RuntimeError, match="modo REAL"):
        diario.verify_account(staged)
    native.account_info.return_value.server = "different-server"
    with pytest.raises(RuntimeError, match="no coincide"):
        diario.verify_account(staged)



def test_explicit_demo_is_separate_from_legacy_publish_config(tmp_path, monkeypatch):
    old, native = setup_feed(tmp_path / "mt5")
    native.account_info.return_value.trade_mode = 0
    staged = prepare_selected_settings(old, native, "DEMO")
    assert staged["trade_mode"] == "DEMO"
    monkeypatch.setattr(smc, "DATA", tmp_path)
    monkeypatch.setattr(diario, "DATA", tmp_path)
    diario.save_json(tmp_path / "cuenta.json", old)
    diario.save_json(tmp_path / MONITOR_SETTINGS_FILE, staged)
    assert smc.monitor_settings() == staged
    assert diario.config() == old  # London/NY exports are not rebound.
    monkeypatch.setattr(diario, "mt5", native)
    assert diario.verify_account(staged).trade_mode == 0
    native.account_info.return_value.trade_mode = 2
    with pytest.raises(RuntimeError, match="modo DEMO"):
        diario.verify_account(staged)
    native.order_send.assert_not_called()


def test_bad_dedicated_scope_does_not_fall_back_to_other_feed(tmp_path, monkeypatch):
    old, _ = setup_feed(tmp_path / "mt5")
    monkeypatch.setattr(smc, "DATA", tmp_path)
    diario.save_json(tmp_path / "cuenta.json", old)
    diario.save_json(tmp_path / MONITOR_SETTINGS_FILE, old)
    with pytest.raises(ValueError, match="invalida"):
        smc.monitor_settings()


def test_scoped_data_read_is_rejected_if_feed_changes_during_request(tmp_path, monkeypatch):
    old, native = setup_feed(tmp_path / "mt5")
    chosen = prepare_selected_settings(old, native, "REAL")
    monkeypatch.setattr(diario, "mt5", native)
    with pytest.raises(RuntimeError, match="no coincide"):
        with diario.connection(chosen):
            native.account_info.return_value.server = "changed-during-read"
    native.order_send.assert_not_called()
