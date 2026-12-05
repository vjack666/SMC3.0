from datetime import datetime, timedelta, timezone
from contextlib import contextmanager
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock
from uuid import uuid4

from diario import read_json
from motor_smc.avisos import MarketNotices
from motor_smc.servicio import MarketPanel
from motor_smc.instrumentos import MT5_SYMBOLS
from watchlist import build_watchlist


NOW = datetime(2026, 11, 20, 15, tzinfo=timezone.utc)
OFFSET = 7200
AT = int(NOW.timestamp()) + OFFSET
ACCOUNT = ("terminal", "demo", 1)


@contextmanager
def temporary_json_path(label):
    """Use a unique flat file in the authorized workspace; clean that file only."""
    root = Path(__file__).resolve().parent
    path = root / f".ict3-test-{label}-{uuid4().hex}.json"
    if path.exists():
        raise RuntimeError(f"Refusing to overwrite existing test artifact: {path}")
    try:
        yield path
    finally:
        if path.exists():
            resolved = path.resolve()
            if resolved.parent != root or not path.is_file():
                raise RuntimeError(f"Refusing unsafe test cleanup: {path}")
            path.unlink()


def snapshot(when, status="qualified", *, evaluated=None):
    return {"symbol": "EURUSD", "asof": when, "book22": [
        {"id": "simulada", "model": "continuation", "direction": -1, "status": status,
         "evaluated": when if evaluated is None else evaluated, "rr": 3.52,
         "entry": 1.10000, "sl": 1.10100, "tp": 1.09648},
    ]}


class MarketNoticesTest(TestCase):
    def test_no_history_on_startup_and_only_new_qualification(self):
        with temporary_json_path("notice") as path:
            notify = Mock()
            monitor = MarketNotices(notify, path)
            monitor.observe_analysis(ACCOUNT, snapshot(AT - 1800), NOW, OFFSET, 2)
            monitor.observe_analysis(ACCOUNT, snapshot(AT - 900, "waiting"), NOW, OFFSET, 2)
            monitor.observe_analysis(ACCOUNT, snapshot(AT, "discarded"), NOW, OFFSET, 2)
            notify.assert_not_called()
            close = AT + 900
            now = NOW + timedelta(seconds=910)
            monitor.observe_analysis(ACCOUNT, snapshot(close), now, OFFSET, 2)
            monitor.observe_analysis(ACCOUNT, snapshot(close), now, OFFSET, 2)
            self.assertEqual(notify.call_count, 1)
            body = notify.call_args.args[1]
            for field in ("Venta", "Ref 1.10000", "SL 1.10100", "TP 1.09648 3.52R", "EC"):
                self.assertIn(field, body)
            history = read_json(path)
            self.assertEqual(len(history["delivered"]), 1)
            self.assertEqual(history["pending"], {})
            restarted = MarketNotices(notify, path)
            restarted.observe_analysis(ACCOUNT, snapshot(AT), now, OFFSET, 2)
            restarted.observe_analysis(ACCOUNT, snapshot(close), now, OFFSET, 2)
            restarted.observe_analysis(ACCOUNT, snapshot(close + 900, evaluated=close + 600),
                                      now + timedelta(seconds=900), OFFSET, 2)
            self.assertEqual(notify.call_count, 1)

    def test_failed_transport_is_pending_then_retried_once_after_restart(self):
        with temporary_json_path("notice-retry") as path:
            failing = Mock(side_effect=RuntimeError("Windows toast unavailable"))
            monitor = MarketNotices(failing, path)
            monitor.observe_analysis(ACCOUNT, snapshot(AT - 900), NOW, OFFSET, 2)
            close = AT
            monitor.observe_analysis(ACCOUNT, snapshot(close), NOW, OFFSET, 2)

            pending = read_json(path)
            self.assertEqual(pending["schema_version"], "ict3.notification-history/2")
            self.assertEqual(pending["delivered"], {})
            self.assertEqual(len(pending["pending"]), 1)
            row = next(iter(pending["pending"].values()))
            self.assertEqual(row["attempts"], 1)

            delivered = Mock(return_value=True)
            restarted = MarketNotices(delivered, path)
            restarted.observe_analysis(ACCOUNT, snapshot(close), NOW + timedelta(seconds=1),
                                       OFFSET, 181)
            delivered.assert_not_called()
            restarted.observe_analysis(ACCOUNT, snapshot(close), NOW + timedelta(seconds=2),
                                       OFFSET, 2)
            restarted.observe_analysis(ACCOUNT, snapshot(close), NOW + timedelta(seconds=3),
                                       OFFSET, 2)

            delivered.assert_called_once()
            final = read_json(path)
            self.assertEqual(len(final["delivered"]), 1)
            self.assertEqual(final["pending"], {})

    def test_legacy_event_map_remains_deduplicated(self):
        with temporary_json_path("notice-legacy") as path:
            key = "existing-account/EURUSD/setup/123"
            from diario import save_json
            save_json(path, {key: NOW.timestamp()})
            monitor = MarketNotices(Mock(return_value=True), path)
            history = monitor._history(NOW)
            self.assertIn(key, history["delivered"])
            self.assertEqual(history["pending"], {})

    def test_corrupt_history_is_not_overwritten_or_notified(self):
        with temporary_json_path("notice-corrupt") as path:
            from diario import save_json
            corrupt = {"known-event": "not-a-timestamp"}
            save_json(path, corrupt)
            notifier = Mock(return_value=True)
            monitor = MarketNotices(notifier, path)
            result = monitor.publish_setups(
                [("new-event", {"id": "new-event", "confirmed": AT, "side": -1,
                                 "source": "ICT3", "entry": 1.1, "stop": 1.2,
                                 "targets": [(1.0, 3.0)], "zone": None,
                                 "model": "continuation"})],
                "EURUSD", NOW, OFFSET, 5)
            self.assertIsNone(result)
            self.assertEqual(read_json(path), corrupt)
            notifier.assert_not_called()

    def test_skip_result_without_recent_close_or_quote(self):
        notify = Mock()
        monitor = MarketNotices(notify)
        monitor.observe_analysis(ACCOUNT, snapshot(AT - 1800), NOW, OFFSET, 2)
        monitor.observe_analysis(ACCOUNT, snapshot(AT - 900), NOW, OFFSET, 2)
        monitor.observe_analysis(ACCOUNT, snapshot(AT), NOW, OFFSET, 181)
        monitor.observe_analysis(ACCOUNT, snapshot(AT + 900), NOW + timedelta(minutes=15), None, 2)
        notify.assert_not_called()

    def test_debounce_connection_and_ignore_startup_failure(self):
        notify = Mock()
        monitor = MarketNotices(notify)
        for seconds, connected in ((0, False), (50, False), (100, False), (120, True),
                                   (150, False), (180, True), (210, False), (250, False), (302, False),
                                   (310, False), (320, True), (330, True), (355, True), (400, True)):
            monitor.observe_connection(ACCOUNT, connected, NOW + timedelta(seconds=seconds))
        self.assertEqual(notify.call_count, 2)
        self.assertIn("sin conexión", notify.call_args_list[0].args[1])
        self.assertIn("recuperada", notify.call_args_list[1].args[1])

    def test_entire_server_instrument_catalog_is_monitored_without_using_view_slots(self):
        panel = MarketPanel(notices=Mock())
        self.assertEqual(panel.watch_scopes, tuple((symbol, "M15") for symbol in MT5_SYMBOLS))
        for symbol in ("EURAUD", "EURCAD", "EURJPY", "AUDUSD", "USDJPY", "GER30", "SPX500"):
            panel.read(symbol, "H1")
        self.assertEqual(len(panel.scopes), len(MT5_SYMBOLS) + 6)
        self.assertTrue(set(panel.watch_scopes) <= panel.scopes.keys())

    def test_m15_scan_reloads_current_server_catalog_and_adds_only_declared_symbols(self):
        from copy import deepcopy
        from unittest.mock import Mock
        from motor_smc.instrumentos import read_instrument_catalog

        original = read_instrument_catalog()
        changed = deepcopy(original)
        changed["forex"].append("USDNOK")
        reader = Mock(side_effect=[original, changed])
        panel = MarketPanel(settings=Mock(side_effect=RuntimeError("offline")),
                            notices=Mock(), state_path=None, catalog_reader=reader)

        panel.refresh_watch_batch([])

        self.assertEqual(reader.call_count, 2)
        self.assertIn(("USDNOK", "M15"), panel.watch_scopes)
        self.assertEqual(panel.universe()["instrument_universe"]["source"],
                         "ict3_server_catalog")

    def test_restart_restores_active_radar_as_stale_until_universe_refreshes(self):
        from unittest.mock import patch

        radar = build_watchlist(cutoff_utc=AT, symbols={"EURUSD": {
            "analysis": {"ict3": {"events": [{
                "event_id": "evt-recovered", "current_state": "ACCEPTED_BREAK_WAIT_RETEST",
                "state_time": AT, "observed_at": AT, "symbol": "EURUSD",
                "direction": -1, "level_name": "PDL", "level": 1.1,
                "entry_authorized": False, "mode": "OBSERVE_ONLY_NO_ORDER",
            }]}}, "last_closed": AT, "coverage_present": True,
            "freshness_status": "FRESH"}})
        saved = {"schema_version": "ict3.monitor-state/1.0", "radar": radar,
                 "radar_cutoff": AT, "processing_checkpoints": {"EURUSD": AT}}
        with patch("motor_smc.servicio.read_json", return_value=saved):
            panel = MarketPanel(notices=Mock(), state_path=Path("monitor-state-test.json"),
                                clock=lambda: datetime.fromtimestamp(AT, timezone.utc))
        restored = panel.watchlist()

        self.assertEqual(restored["scenarios"][0]["evidence_refs"], ["evt-recovered"])
        self.assertTrue(restored["radar_stale"])
        self.assertEqual(panel.processing_checkpoints["EURUSD"], AT)

    def test_restart_rejects_non_epoch_checkpoint_without_overwriting_it(self):
        from unittest.mock import patch

        saved = {"schema_version": "ict3.monitor-state/1.0",
                 "radar": {"mode": "OBSERVE_ONLY_NO_ORDER", "entry_authorized": False,
                           "scenarios": []},
                 "radar_cutoff": 10, "processing_checkpoints": {}}
        with patch("motor_smc.servicio.read_json", return_value=saved):
            panel = MarketPanel(notices=Mock(), state_path=Path("existing-state.json"))

        self.assertIsNone(panel.radar)
        self.assertEqual(panel.processing_checkpoints, {})

    def test_closed_m15_rebuild_persists_cutoff_and_per_symbol_checkpoint(self):
        from unittest.mock import patch

        with patch("motor_smc.servicio.read_json", return_value={}), \
                patch("motor_smc.servicio.save_json") as save:
            panel = MarketPanel(notices=Mock(), state_path=Path("monitor-state-test.json"))
            panel.scopes[("EURUSD", "M15")].payload = {
                "analysis": {"latest_closed": AT, "asof": AT, "ict3": {"events": []}},
                "m15_closed": AT, "state": "current", "recovery": {"state": "COMPLETE"},
            }
            panel._rebuild_radar(AT)

        state = save.call_args.args[1]
        self.assertEqual(state["schema_version"], "ict3.monitor-state/1.0")
        self.assertEqual(state["radar_cutoff"], AT)
        self.assertEqual(state["processing_checkpoints"]["EURUSD"], AT)
        self.assertFalse(state["radar"]["entry_authorized"])

    def test_batch_reuses_calculation_until_closed_signature_changes(self):
        from test_motor_smc import bars_at

        source = bars_at(AT)
        full = Mock(return_value=(5, .00001, source, ()))
        probe = Mock(return_value={"EURUSD": ({"M15": source["M15"]}, AT, AT)})
        monitor = MarketPanel(lambda: {"terminal": "mock", "login": 1, "server": "demo"},
                              bars=full, analysis=Mock(return_value={
                                  "symbol": "EURUSD", "asof": AT, "latest_closed": AT,
                                  "ict3": {"mode": "OBSERVE_ONLY_NO_ORDER", "events": []}}),
                              openings=Mock(), clock=lambda: NOW, notices=Mock(), watch_heads=probe,
                              state_path=None)
        key = ("EURUSD", "M15")
        batch = [(key, monitor.scopes[key])]
        monitor.refresh_watch_batch(batch)
        monitor.refresh_watch_batch(batch)
        self.assertEqual(full.call_count, 1)
        self.assertEqual(monitor.notices.observe_analysis.call_count, 1)
        self.assertEqual(monitor.universe()["intraday"]["EURUSD"]["closed"], AT)
