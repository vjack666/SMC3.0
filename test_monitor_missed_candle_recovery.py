"""Controlled recovery replay: a later poll re-analyzes available closed bars."""
from datetime import datetime, timezone
from unittest.mock import Mock, patch

from ict import closed_frame
from motor_smc.servicio import MarketPanel


BASE = 1_796_000_000
OFFSET = 7200
SETTINGS = {"terminal": "test-terminal", "server": "demo", "login": 1}
CATALOG = {"forex": ["EURUSD"], "indices": {}, "commodities": {}}


def row(opened, close=1.1):
    return (opened, close, close + .001, close - .001, close)


class ControlledFeed:
    def __init__(self):
        self.history = None
        self.now = None
        self.analyzed_closed_bars = []
        self.analyzed_cutoffs = []
        self.stale_by = 0

    def head(self, settings, symbol, frame):
        heads = {tf: bars[-2:] for tf, bars in self.history.items()}
        broker_clock = int(self.now.timestamp()) + OFFSET
        return heads, broker_clock - self.stale_by, broker_clock

    def bars(self, settings, symbol, frames):
        return 5, .00001, self.history, ()

    def analyze(self, symbol, frame, source, cutoff=None):
        history = source[2]
        closed = closed_frame(history["M15"], "M15", cutoff)
        self.analyzed_closed_bars.append(tuple(int(value) for value in closed["closed"]))
        self.analyzed_cutoffs.append(cutoff)
        last = int(closed.iloc[-1]["closed"])
        return {"symbol": symbol, "asof": last, "latest_closed": last,
                "ict3": {"mode": "OBSERVE_ONLY_NO_ORDER", "events": []}}


def history_for(opens):
    return {
        "D1": (row(BASE - 86400), row(BASE)),
        "H4": (row(BASE - 14400), row(BASE)),
        "H1": (row(BASE - 3600), row(BASE)),
        "M15": tuple(row(opened) for opened in opens),
    }


def test_poll_recovery_reanalyzes_available_bars_without_fabricating_gap_bars():
    feed = ControlledFeed()
    feed.history = history_for((BASE - 900, BASE, BASE + 900))
    feed.now = datetime.fromtimestamp(BASE + 910 - OFFSET, timezone.utc)
    panel = MarketPanel(settings=lambda: SETTINGS, head=feed.head, bars=feed.bars,
                        analysis=feed.analyze, openings=Mock(), notices=Mock(),
                        clock=lambda: feed.now, state_path=None,
                        catalog_reader=lambda: CATALOG)
    scope = panel.scopes[("EURUSD", "M15")]

    # First poll: the bar at BASE+900 is just closed.
    first = panel.refresh("EURUSD", "M15", scope)
    scope.payload = first
    panel._rebuild_radar(first["m15_closed"])
    assert first["m15_closed"] == BASE + 900
    assert panel.processing_checkpoints["EURUSD"] == BASE + 900

    # The next poll arrives after a gap. MT5 has the real bars at BASE+900 and
    # BASE+2700, but has no bar opened at BASE+1800; the forming bar is last.
    feed.history = history_for((BASE - 900, BASE, BASE + 900,
                                BASE + 2700, BASE + 3600))
    feed.now = datetime.fromtimestamp(BASE + 3610 - OFFSET, timezone.utc)
    recovered = panel.refresh("EURUSD", "M15", scope)
    scope.payload = recovered
    panel._rebuild_radar(recovered["m15_closed"])

    assert recovered["m15_closed"] == BASE + 3600
    assert panel.processing_checkpoints["EURUSD"] == BASE + 3600
    assert feed.analyzed_cutoffs[-2:] == [BASE + 1800, BASE + 3600]
    assert feed.analyzed_closed_bars[-2] == (BASE, BASE + 900, BASE + 1800)
    assert feed.analyzed_closed_bars[-1] == (BASE, BASE + 900, BASE + 1800, BASE + 3600)
    assert BASE + 2700 not in feed.analyzed_cutoffs[-2:]
    assert panel.radar_cutoff == BASE + 3600
    assert panel.radar["entry_authorized"] is False
    assert recovered["recovery"]["state"] == "COMPLETE"

    # Polling the same close again refreshes the displayed snapshot but does
    # not replay the already processed event or send a second notice.
    notice_count = panel.notices.observe_analysis.call_count
    duplicate = panel.refresh("EURUSD", "M15", scope)
    assert duplicate["recovery"]["state"] == "COMPLETE"
    assert panel.processing_checkpoints["EURUSD"] == BASE + 3600
    assert panel.notices.observe_analysis.call_count == notice_count


def test_stale_mt5_quote_pauses_recovery_without_advancing_checkpoint():
    feed = ControlledFeed()
    feed.history = history_for((BASE - 900, BASE, BASE + 900))
    feed.now = datetime.fromtimestamp(BASE + 910 - OFFSET, timezone.utc)
    feed.stale_by = 181
    panel = MarketPanel(settings=lambda: SETTINGS, head=feed.head, bars=feed.bars,
                        analysis=feed.analyze, openings=Mock(), notices=Mock(),
                        clock=lambda: feed.now, state_path=None,
                        catalog_reader=lambda: CATALOG)
    before = dict(panel.processing_checkpoints)

    paused = panel.refresh("EURUSD", "M15", panel.scopes[("EURUSD", "M15")])

    assert paused["recovery"]["state"] == "PAUSED"
    assert paused["recovery"]["reason"] == "MT5_DATA_STALE_OR_CLOCK_UNVERIFIED"
    assert panel.processing_checkpoints == before == {}
    panel.notices.observe_analysis.assert_not_called()


def test_replay_pins_higher_and_lower_timeframes_to_the_same_settings():
    feed = ControlledFeed()
    feed.history = history_for((BASE - 900, BASE, BASE + 900))
    feed.now = datetime.fromtimestamp(BASE + 910 - OFFSET, timezone.utc)
    settings = Mock(side_effect=[SETTINGS, {**SETTINGS, "login": 2}])
    bars = Mock(wraps=feed.bars)
    panel = MarketPanel(settings=settings, head=feed.head, bars=bars,
                        analysis=feed.analyze, openings=Mock(), notices=Mock(),
                        clock=lambda: feed.now, state_path=None,
                        catalog_reader=lambda: CATALOG)

    def complete(raw, digits, load_lower, *, cutoff):
        return raw, load_lower(), None

    with patch("motor_smc.servicio.complete_ict_observation", side_effect=complete):
        observed = panel.refresh("EURUSD", "M15", panel.scopes[("EURUSD", "M15")])

    assert observed["recovery"]["state"] == "COMPLETE"
    settings.assert_called_once_with()
    assert [call.args[0] for call in bars.call_args_list] == [SETTINGS, SETTINGS]
    assert bars.call_args_list[-1].args[2] == ("M5", "M1")


def test_checkpoint_older_than_available_mt5_history_does_not_skip_gap():
    feed = ControlledFeed()
    feed.history = history_for((BASE - 900, BASE, BASE + 900,
                                BASE + 1800, BASE + 2700))
    feed.now = datetime.fromtimestamp(BASE + 2710 - OFFSET, timezone.utc)
    panel = MarketPanel(settings=lambda: SETTINGS, head=feed.head, bars=feed.bars,
                        analysis=feed.analyze, openings=Mock(), notices=Mock(),
                        clock=lambda: feed.now, state_path=None,
                        catalog_reader=lambda: CATALOG)
    panel.processing_checkpoints["EURUSD"] = BASE - 7200

    blocked = panel.refresh("EURUSD", "M15", panel.scopes[("EURUSD", "M15")])

    assert blocked["recovery"]["state"] == "BLOCKED"
    assert blocked["recovery"]["reason"] == "CHECKPOINT_BEFORE_AVAILABLE_HISTORY"
    assert panel.processing_checkpoints["EURUSD"] == BASE - 7200
    assert feed.analyzed_cutoffs == []
    panel.notices.observe_analysis.assert_not_called()
