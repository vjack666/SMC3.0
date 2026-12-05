"""Use real ICT replay and injected notifications; no live audio or MT5."""
from copy import deepcopy
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

from motor_smc.avisos import MarketNotices
from motor_smc.setup_alerts import book_notice, current_setups, ict_notice
from test_ict3_confirm import T0, bullish_bars, make_event, make_result, m1_bullish_bars, source
from test_market_notices import snapshot

CLOSE = T0 + 1200
OFFSET = 7200
NOW = datetime.fromtimestamp(CLOSE - OFFSET + 10, timezone.utc)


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


def ict_setup():
    raw = make_result([make_event()])
    setup = current_setups(raw, source(bullish_bars(), m1_bullish_bars()), CLOSE, 3)
    assert len(setup) == 1
    assert raw["ict3"]["events"][0]["current_state"] == "RETESTING_POI"
    return setup[0]


def test_ict_replay_retains_real_prices_and_no_invented_second_target():
    event, reference = ict_setup()
    plan = ict_notice(event, reference, CLOSE)
    assert plan is not None, (event, reference)
    assert reference > plan["stop"]
    assert len(plan["targets"]) == 2
    assert plan["targets"][1][0] == 1.216
    one = event | {"target_liquidity": [row for row in event["target_liquidity"]
                                         if row["price"] == event["target_price"]]}
    assert ict_notice(one, reference, CLOSE) is None
    assert plan["targets"][0][0] == event["target_price"]
    assert event["entry_authorized"] is False
    assert plan["zone"] == ("FVG", 1.195, 1.205)


def test_no_ict_alert_with_future_data_missing_m5_or_wrong_side():
    raw = make_result([make_event()])
    rows = source(bullish_bars(), m1_bullish_bars())
    assert not current_setups(raw, rows, CLOSE - 600, 3)
    raw = make_result([make_event()])
    assert not current_setups(raw, source(tuple(r for r in bullish_bars() if r[0]+300 < CLOSE)), CLOSE, 3)
    event, reference = ict_setup()
    assert ict_notice(event | {"direction": -1}, reference, CLOSE) is None
    assert ict_notice(event | {"entry_authorized": True}, reference, CLOSE) is None
    assert ict_notice(event | {"defense_at": CLOSE + 1}, reference, CLOSE) is None
    assert ict_notice(event | {"pending_evidence": [], "stop_price": reference + .01}, reference, CLOSE) is None


def test_group_book_and_ict_once_without_backfill():
    setup = ict_setup()
    with temporary_json_path("seen") as path:
        notify = Mock()
        monitor = MarketNotices(notify, path)
        monitor.observe_analysis(("test",), snapshot(CLOSE-900), NOW, OFFSET, 1)
        monitor.observe_analysis(("test",), snapshot(CLOSE), NOW, OFFSET, 1,
                                 ict_setups=[setup], digits=5)
        monitor.observe_analysis(("test",), snapshot(CLOSE), NOW, OFFSET, 1,
                                 ict_setups=[setup], digits=5)
        assert notify.call_count == 1
        assert "ICT3" in notify.call_args.args[1]
        assert "L22" in notify.call_args.args[1]
        reboot = MarketNotices(notify, path)
        reboot.observe_analysis(("test",), snapshot(CLOSE-900), NOW, OFFSET, 1)
        reboot.observe_analysis(("test",), snapshot(CLOSE), NOW, OFFSET, 1,
                                ict_setups=[setup], digits=5)
        assert notify.call_count == 1


def test_refuses_invalid_geometry_and_stale_quote():
    wrong = snapshot(CLOSE)["book22"][0] | {"sl": 1.09900}
    assert book_notice(wrong, CLOSE) is None
    notify = Mock()
    monitor = MarketNotices(notify)
    monitor.observe_analysis(("test",), snapshot(CLOSE-900), NOW, OFFSET, 1)
    monitor.observe_analysis(("test",), snapshot(CLOSE), NOW, OFFSET, 181,
                             ict_setups=[ict_setup()])
    notify.assert_not_called()
