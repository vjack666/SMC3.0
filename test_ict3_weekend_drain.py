from datetime import datetime
import http.client
import io
from threading import Event, Thread
from unittest.mock import Mock

import pytest

import smc
from motor_smc.ny_snapshot import NY, NewYorkSnapshotService
from motor_smc.servicio import MarketPanel


def test_shutdown_blocks_new_http_processing_and_signals_internal_workers(monkeypatch):
    market = Mock()
    publication = Mock()
    with smc.LocalServer(("127.0.0.1", 0), smc.Handler, market=market,
                         notify=False, ny_snapshot=publication) as server:
        serving = Thread(target=server.serve_forever)
        serving.start()
        try:
            server.begin_shutdown()
            client = http.client.HTTPConnection(*server.server_address, timeout=3)
            try:
                client.request("POST", "/api/sync", headers={"Host": smc.LOCAL})
                assert client.getresponse().status == 503
            finally:
                client.close()
        finally:
            monkeypatch.setattr(smc.sys, "stdin", io.StringIO('{"action":"STOP"}\n'))
            smc._managed_shutdown_reader(server)
            serving.join(3)
        assert not serving.is_alive()
        assert market.begin_shutdown.called
        assert publication.begin_shutdown.called


def test_market_reports_stall_and_drains_inflight_work(tmp_path, monkeypatch):
    entered = Event()
    release = Event()
    finished = Event()
    panel = MarketPanel(state_path=tmp_path / "monitor.json")

    def refresh(*args):
        entered.set()
        release.wait(5)
        finished.set()
        return {"state": "current"}

    monkeypatch.setattr(panel, "refresh", refresh)
    assert panel.engine_status()["state"] == "STARTING"
    with panel:
        panel.read("EURUSD", "M15")
        try:
            assert entered.wait(3)
            assert panel.engine_status()["state"] == "LIVE"
            panel.last_engine_tick -= 181
            assert panel.engine_status()["state"] == "STALLED"
            panel.begin_shutdown()
            assert panel.engine_status()["state"] == "STOPPING"
        finally:
            release.set()
    assert finished.is_set()
    assert not panel.thread.is_alive()


def test_shutdown_keeps_existing_checkpoint_if_persistence_fails(tmp_path, monkeypatch):
    path = tmp_path / "checkpoint.json"
    path.write_text("{}", encoding="utf-8")
    panel = MarketPanel(state_path=path)
    panel.state_persistence_error = "simulated"

    def fail_replace(*args):
        raise OSError("interrupted write")

    monkeypatch.setattr("pathlib.Path.replace", fail_replace)
    with pytest.raises(RuntimeError, match="checkpoint"):
        with panel:
            pass
    assert path.read_text(encoding="utf-8") == "{}"
    assert list(tmp_path.iterdir()) == [path]


def test_ny_shutdown_drains_and_records_inflight_publication(monkeypatch, caplog):
    entered = Event()
    release = Event()
    now = datetime(2026, 12, 4, 8, 17, tzinfo=NY)

    def publish(repo, *, scheduled):
        entered.set()
        release.wait(5)
        return {"status": "PUBLISHED", "snapshot_id": "fixture"}

    service = NewYorkSnapshotService(clock=lambda: now, runner=publish)
    proof = {"status": "PUBLISHED", "verified_remote": True,
             "snapshot_id": "fixture", "latest_commit": "abc"}
    monkeypatch.setattr(service, "_already_published",
                        lambda date, allow_newer=False: proof if allow_newer else None)
    with service:
        try:
            assert entered.wait(3)
            service.begin_shutdown()
            assert service.status()["state"] == "RUNNING"
        finally:
            release.set()
    assert service.status()["state"] == "PUBLISHED"
    assert "verificado=True" in caplog.text
