import http.client
import io
from threading import Event, Thread
from unittest.mock import Mock

import smc
from motor_smc.servicio import MarketPanel


def test_shutdown_blocks_new_http_processing_and_signals_internal_workers(monkeypatch):
    market = Mock()
    with smc.LocalServer(("127.0.0.1", 0), smc.Handler, market=market,
                         notify=False) as server:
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


def test_market_reports_stall_and_drains_inflight_work(monkeypatch):
    entered = Event()
    release = Event()
    finished = Event()
    panel = MarketPanel()

    def refresh(*args):
        entered.set()
        release.wait(5)
        finished.set()
        return {"state": "current"}

    monkeypatch.setattr(panel, "refresh", refresh)
    assert panel.engine_status()["state"] == "STARTING"
    with panel:
        scope = next(iter(panel.scopes.values()), None)
        if scope is None:
            scope = panel.read("EURUSD", "M15")
            assert scope["state"] == "loading"
        # Direct read adds a user-visible scope, which the worker then refreshes.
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
