"""UI integration against the isolated local /api/market endpoint."""
import shutil
import subprocess
from pathlib import Path
import threading

import pytest

import smc
from smc import Handler, LocalServer


class SequenceMarket:
    def __init__(self):
        old_chart = {"digits": 5,
                     "rows": [[100, 1.1, 1.2, 1.0, 1.15], [101, 1.15, 1.25, 1.1, 1.2]],
                     "markers": ["alpha-poi"]}
        new_chart = {"digits": 3,
                     "rows": [[200, 1.2, 1.3, 1.1, 1.25], [201, 1.25, 1.35, 1.2, 1.3]],
                     "markers": ["beta-bos", "beta-poi"]}
        self.responses = [
            self._payload("Broker-A", "mt5:alpha-contract", "EURUSD.a", "CURRENT", old_chart),
            self._payload("Broker-B", "mt5:beta-contract", "EURUSDpro", "WARMING", None),
            self._payload("Broker-B", "mt5:beta-contract", "EURUSDpro", "CURRENT", new_chart),
            self._payload("Broker-B", "mt5:beta-contract", "EURUSDpro", "CURRENT", new_chart),
        ]

    @staticmethod
    def _payload(server, source_id, broker_symbol, status, chart):
        source = {"provider": "MT5", "server": server, "source_id": source_id,
                  "canonical_symbol": "EURUSD", "broker_symbol": broker_symbol,
                  "timeframes": ["D1", "H4", "H1", "M15"], "status": status,
                  "range": ({"first_open": 100, "last_open": 101, "timeframe": "M15"}
                            if status == "CURRENT" else None),
                  "mode": "OBSERVE_ONLY_NO_ORDER", "entry_authorized": False}
        return {"symbol": "EURUSD", "frame": "M15", "state": "current" if chart else "loading",
                "source": source, "chart": chart,
                "analysis": {"events": [{"id": source_id + "-marker"}]},
                "analysis_at": "2026-12-11T15:00:00+00:00",
                "checked_at": "2026-12-11T15:00:00+00:00"}

    def read(self, symbol, frame):
        assert (symbol, frame) == ("EURUSD", "M15")
        return self.responses.pop(0)


def test_service_response_flows_through_real_ui_helpers_and_chart_refresh():
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is unavailable; no browser automation dependency is installed")
    server = LocalServer(("127.0.0.1", 0), Handler, market=SequenceMarket(), notify=False)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address
        result = subprocess.run(
            [node, str(Path(__file__).with_name("test_m6_ui_e2e.js")),
             f"http://{host}:{port}", smc.LOCAL],
            check=False, capture_output=True, text=True, timeout=20,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert "historical warming, new-source chart markers" in result.stdout
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
