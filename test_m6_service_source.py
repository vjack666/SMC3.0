"""Service source identity is explicit and warming data stays unqualified."""
from datetime import datetime, timezone
from motor_smc import servicio
from motor_smc.servicio import MarketPanel, PanelScope
from test_motor_smc import bars_at


def test_source_identity_tracks_server_symbol_timeframes_and_warmup():
    now = datetime(2026, 12, 11, 15, tzinfo=timezone.utc)
    old_settings = {"terminal": "terminal.exe", "server": "Broker-A", "login": 1,
                    "ict3_broker_symbols": {"EURUSD": "EURUSD.a"}}
    new_settings = {**old_settings, "server": "Broker-B",
                    "ict3_broker_symbols": {"EURUSD": "EURUSD.pro"}}
    source = bars_at(100)
    heads = {tf: tuple(rows[-2:]) for tf, rows in source.items()}
    panel = MarketPanel(settings=lambda: old_settings,
                        head=lambda *_: (heads, int(now.timestamp()), int(now.timestamp())),
                        bars=lambda *_: (3, .001, source, ()),
                        analysis=lambda *_: {"asof": 100}, openings=lambda *_: {},
                        clock=lambda: now, notices=None)
    scope = PanelScope(0)
    first = panel.refresh("EURUSD", "M15", scope, probe=(heads, int(now.timestamp()), int(now.timestamp())))
    assert first["source"]["server"] == "Broker-A"
    assert first["source"]["broker_symbol"] == "EURUSD.a"
    assert first["source"]["timeframes"] == ["D1", "H4", "H1", "M15"]
    assert first["source"]["status"] == "CURRENT"
    assert first["source"]["mode"] == "OBSERVE_ONLY_NO_ORDER"
    assert first["source"]["entry_authorized"] is False
    assert first["source"]["source_id"].startswith("mt5:")

    panel.settings = lambda: {**old_settings, "login": 999}
    same_contract = panel.refresh("EURUSD", "M15", scope, probe=RuntimeError("warming"))
    assert same_contract["source"]["source_id"] == first["source"]["source_id"]

    panel.settings = lambda: new_settings
    second = panel.refresh("EURUSD", "M15", scope, probe=RuntimeError("warming"))
    assert second["source"]["server"] == "Broker-B"
    assert second["source"]["broker_symbol"] == "EURUSD.pro"
    assert second["source"]["source_id"] != first["source"]["source_id"]
    assert second["source"]["status"] == "WARMING"
    assert "chart" not in second

    panel.settings = lambda: {**new_settings,
                              "ict3_broker_symbols": {"EURUSD": "EURUSD.x"}}
    third = panel.refresh("EURUSD", "M15", scope, probe=RuntimeError("warming"))
    assert third["source"]["server"] == "Broker-B"
    assert third["source"]["source_id"] != second["source"]["source_id"]


def test_source_identity_hash_covers_server_and_canonical_real_contract_pair():
    make_id = servicio._market_source_id
    base = make_id("MT5", "Broker-B", "EURUSD", "EURUSDpro", 3, .001)
    assert base == make_id("MT5", "Broker-B", "EURUSD", "EURUSDpro", 3, .001)
    assert base != make_id("MT5", "Broker-C", "EURUSD", "EURUSDpro", 3, .001)
    assert base != make_id("MT5", "Broker-B", "EURUSD", "EURUSD.a", 5, .00001)
    assert base != make_id("MT5", "Broker-B", "EURUSD", "EURUSDpro", 5, .00001)


def test_service_passes_resolved_broker_symbol_to_feed_and_ict_analysis(monkeypatch):
    now = datetime(2026, 12, 11, 15, tzinfo=timezone.utc)
    settings = {"terminal": "terminal.exe", "server": "Broker-B", "login": 1}
    source = bars_at(100)
    heads = {tf: tuple(rows[-2:]) for tf, rows in source.items()}
    resolved = {"status": "RESOLVED", "broker_symbol": "EURUSDpro",
                "digits": 3, "tick_size": .001}
    seen = {"head": None, "bars": None}

    def fake_head(selected_settings, symbol, frame):
        seen["head"] = selected_settings["ict3_broker_symbols"][symbol]
        return heads, int(now.timestamp()), int(now.timestamp())

    def fake_bars(selected_settings, symbol, frames):
        seen["bars"] = selected_settings["ict3_broker_symbols"][symbol]
        return 3, .001, source, ()

    monkeypatch.setattr(servicio, "read_market_head", fake_head)
    monkeypatch.setattr(servicio, "resolve_feed_instrument", lambda *_: resolved)
    panel = MarketPanel(settings=lambda: settings, head=fake_head, bars=fake_bars,
                        analysis=lambda *_: {"asof": 100}, openings=lambda *_: {},
                        clock=lambda: now, notices=None)
    result = panel.refresh("EURUSD", "M15", PanelScope(0))
    assert seen == {"head": "EURUSDpro", "bars": "EURUSDpro"}
    assert result["source"]["broker_symbol"] == "EURUSDpro"
    assert result["source"]["digits"] == 3 and result["source"]["tick_size"] == .001
    assert result["source"]["status"] == "CURRENT"
