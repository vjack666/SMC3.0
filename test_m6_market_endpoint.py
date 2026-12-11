"""Isolated `/api/market` endpoint carries broker source identity to the UI."""
import http.client
import json
import threading
from unittest.mock import patch

import smc
from smc import Handler, LOCAL, LocalServer


def test_market_endpoint_exposes_current_source_without_account_identity():
    source = {
        "provider": "MT5", "server": "Broker-B", "source_id": "mt5:abcdef",
        "canonical_symbol": "EURUSD", "broker_symbol": "EURUSDpro",
        "timeframes": ["D1", "H4", "H1", "M15"], "status": "CURRENT",
        "range": {"first_open": 1796800000, "last_open": 1797000000,
                  "timeframe": "M15"},
        "mode": "OBSERVE_ONLY_NO_ORDER", "entry_authorized": False,
    }

    class Market:
        def read(self, symbol, frame):
            return {"symbol": symbol, "frame": frame, "state": "current", "source": source}

    server = LocalServer(("127.0.0.1", 0), Handler, market=Market(), notify=False)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address
        connection = http.client.HTTPConnection(host, port, timeout=5)
        with patch.object(smc, "config", return_value={}):
            connection.request("GET", "/api/market?symbol=EURUSD&tf=M15", headers={"Host": LOCAL})
            response = connection.getresponse()
            payload = json.loads(response.read())
        connection.close()
        assert response.status == 200
        assert payload["source"]["server"] == "Broker-B"
        assert payload["source"]["broker_symbol"] == "EURUSDpro"
        assert payload["source"]["timeframes"] == ["D1", "H4", "H1", "M15"]
        assert payload["source"]["entry_authorized"] is False
        assert "login" not in payload["source"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
