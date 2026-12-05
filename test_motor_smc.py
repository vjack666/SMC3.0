from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from account_state import STATE_SCOPE
from motor_smc.instrumentos import ALERT_SYMBOLS, MT5_SYMBOLS, resolve_mt5_symbol
from motor_smc.mt5_feed import read_watch_heads
from motor_smc.servicio import MarketPanel, PanelScope


SETTINGS = {"terminal": "example", "server": "demo", "login": 1}
NOW = datetime(2026, 11, 20, 15, tzinfo=timezone.utc)
TICK = int(NOW.timestamp()) + 7200
PROFILES = ("D1", "H4", "H1", "M15")


def bars_at(current, forming=1.1):
    return {tf: ((current - 100, 1.1, 1.2, 1.0, 1.1), (current, 1.1, 1.2, 1.0, forming))
            for tf in PROFILES}


def broker_info(name, *, description="", base="", profit="", custom=False, expiration=0):
    return SimpleNamespace(name=name, description=description, currency_base=base,
                           currency_profit=profit, custom=custom, expiration_time=expiration)


class ScopedBrokerMappingTest(TestCase):
    def test_exact_symbol_and_verified_index_alias_leave_legacy_lookup_unchanged(self):
        api = Mock()
        rows = {
            "EURUSD": broker_info("EURUSD"),
            "USTEC": broker_info("USTEC", description="US Tech 100 Index"),
        }
        api.symbol_info.side_effect = rows.get
        scoped = {**SETTINGS, "state_scope": STATE_SCOPE}

        self.assertEqual(resolve_mt5_symbol(api, SETTINGS, "NDX100"), "NDX100")
        api.symbol_info.assert_not_called()
        self.assertEqual(resolve_mt5_symbol(api, scoped, "EURUSD"), "EURUSD")
        self.assertEqual(resolve_mt5_symbol(api, scoped, "NDX100"), "USTEC")
        api.symbols_get.assert_not_called()

    def test_invalid_alias_or_ambiguous_fx_does_not_substitute_another_contract(self):
        api = Mock()
        api.symbol_info.side_effect = {
            "US500": broker_info("US500", description="S&P 500mini"),
        }.get
        api.symbols_get.return_value = (
            broker_info("EURUSD.a", base="EUR", profit="USD"),
            broker_info("EURUSD.b", base="EUR", profit="USD"),
            broker_info("EURUSD.c", base="EUR", profit="USD", expiration=1700000000),
            broker_info("EURUSD.d", base="EUR", profit="AUD"),
        )
        scoped = {**SETTINGS, "state_scope": STATE_SCOPE}

        with self.assertRaisesRegex(RuntimeError, "equivalente verificado"):
            resolve_mt5_symbol(api, scoped, "SPX500")
        with self.assertRaisesRegex(RuntimeError, "ambiguo"):
            resolve_mt5_symbol(api, scoped, "EURUSD")
        api.symbol_select.assert_not_called()

    def test_batch_uses_broker_codes_for_ohlc_and_clock_and_isolates_unavailable_symbols(self):
        api = Mock()
        api.symbol_info.side_effect = {
            "DE40": broker_info("DE40", description="Germany 40 Index"),
        }.get
        api.symbols_get.return_value = (broker_info("EURUSD.demo", base="EUR", profit="USD"),)
        api.symbol_info_tick.side_effect = {
            "EURUSD.demo": SimpleNamespace(time=TICK),
            "DE40": SimpleNamespace(time=TICK - 5),
        }.get
        scoped = {**SETTINGS, "state_scope": STATE_SCOPE}
        rates = bars_at(10)["M15"]

        with patch("motor_smc.mt5_feed.mt5", api), \
                patch("motor_smc.mt5_feed.connection", return_value=nullcontext()), \
                patch("motor_smc.mt5_feed.read_head_bars", return_value=rates) as head:
            observed = read_watch_heads(scoped, ("GER30", "UKOUSD"))

        self.assertEqual(observed["GER30"], ({"M15": rates}, TICK - 5, TICK))
        self.assertIsInstance(observed["UKOUSD"], RuntimeError)
        head.assert_called_once_with("DE40", "M15")
        api.symbol_select.assert_not_called()


class MarketPanelTest(TestCase):
    def setUp(self):
        self.head = Mock(return_value=(bars_at(10), TICK, TICK))
        self.history = Mock(return_value=(5, 0.00001, bars_at(10), ()))
        self.analysis = Mock(return_value={"enabled": True})
        self.openings = Mock(return_value={"checks": []})
        self.now = NOW
        self.panel = MarketPanel(lambda: SETTINGS, self.head, self.history, self.analysis,
                                 self.openings, clock=lambda: self.now, daily=Mock(return_value=10))
        self.scope = PanelScope(0)

    def refresh(self):
        self.scope.payload = self.panel.refresh("EURUSD", "M15", self.scope)
        return self.scope.payload

    def test_forming_candle_changes_chart_without_recalculating_analysis(self):
        self.assertEqual(self.refresh()["state"], "current")
        self.head.return_value = (bars_at(10, forming=1.16), TICK, TICK)
        active = self.refresh()
        self.assertEqual(active["chart"]["rows"][-1][-1], 1.16)
        self.assertEqual((self.history.call_count, self.analysis.call_count, self.openings.call_count), (1, 1, 1))
        self.head.return_value = (bars_at(20), TICK, TICK)
        self.history.return_value = (5, 0.00001, bars_at(20), ())
        self.refresh()
        self.assertEqual((self.history.call_count, self.analysis.call_count, self.openings.call_count), (2, 2, 2))

    def test_disconnect_keeps_last_success_and_recovers_without_duplicate_calculation(self):
        self.head.side_effect = RuntimeError("Terminal desconectado")
        self.assertEqual(self.refresh()["state"], "unavailable")
        self.head.side_effect = None
        good = self.refresh()
        self.now += timedelta(seconds=8)
        self.head.side_effect = RuntimeError("Terminal desconectado")
        failed = self.refresh()
        self.assertEqual(failed["state"], "stale")
        self.assertEqual(failed["last_success"], good["last_success"])
        self.assertEqual(failed["chart"], good["chart"])
        self.head.side_effect = None
        self.assertEqual(self.refresh()["state"], "current")
        self.assertEqual(self.analysis.call_count, 1)

    def test_daily_pass_reports_only_observed_assets_and_leaves_alerts_unchanged(self):
        universe = self.panel.universe()
        self.assertEqual((universe["total"], universe["assets"]), (33, {}))
        self.assertEqual(universe["instrument_universe"]["source"], "ict3_server_catalog")
        self.assertEqual(universe["instrument_universe"]["supported_count"], 33)
        for symbol in MT5_SYMBOLS:
            self.panel.refresh_universe()
            self.panel.daily.assert_called_with(SETTINGS, symbol)
        self.assertEqual(set(self.panel.universe()["assets"]), set(MT5_SYMBOLS))
        self.assertEqual(ALERT_SYMBOLS, ("EURUSD", "GBPJPY", "US30"))
        with self.assertRaises(ValueError):
            self.panel.read("TVC:DXY", "D1")

    def test_read_ages_cached_result_during_a_slow_worker(self):
        self.refresh()
        self.panel.scopes["EURUSD", "M15"] = self.scope
        self.now += timedelta(seconds=30)
        with patch("motor_smc.servicio.monotonic", return_value=30):
            self.assertEqual(self.panel.read("EURUSD", "M15")["state"], "stale")
