"""Watchlist builder: causal, pure, observe-only contract tests."""
import unittest

from watchlist import BASELINE_UNAVAILABLE, SCHEMA_VERSION, build_watchlist


def event(event_id="evt_a", state="ACCEPTED_BREAK_WAIT_RETEST", level=1.2,
          observed=1795500000, state_time=None, **extra):
    row = {
        "event_id": event_id,
        "current_state": state,
        "state_time": state_time if state_time is not None else observed,
        "observed_at": observed,
        "accept_time": observed,
        "symbol": "EURUSD",
        "direction": -1,
        "level_name": "PDL",
        "level": level,
        "entry_authorized": False,
        "mode": "OBSERVE_ONLY_NO_ORDER",
        "pending_evidence": [],
        "wait_reason": "CAUSAL_POI_NOT_CONFIRMED",
        "observation_windows": [4, 8, 16, 32],
    }
    row.update(extra)
    return row


def symbol(**overrides):
    row = {
        "analysis": {"status": "WAIT_CONTEXT", "context_reason": "short_in_discount",
                     "asof": 1795508100, "latest_closed": 1795508100,
                     "ict3": {"mode": "OBSERVE_ONLY_NO_ORDER", "events": []}},
        "freshness_status": "FRESH",
        "last_closed": 1795508100,
        "coverage_present": True,
        "feed_supported": True,
        "auto_watch": True,
        "fvg_context": None,
    }
    row.update(overrides)
    return row


class WatchlistContractTests(unittest.TestCase):
    def test_empty_builder_reports_baseline_unavailable_and_observe_only(self):
        radar = build_watchlist(cutoff_utc=1795508100, symbols={}, previous=None)

        self.assertEqual(radar["schema_version"], SCHEMA_VERSION)
        self.assertEqual(radar["cutoff_utc"], 1795508100)
        self.assertEqual(radar["cutoff_utc_iso"], "2026-11-24T08:15:00Z")
        self.assertEqual(radar["mode"], "OBSERVE_ONLY_NO_ORDER")
        self.assertFalse(radar["entry_authorized"])
        self.assertEqual(radar["baseline"]["status"], BASELINE_UNAVAILABLE)
        self.assertEqual(radar["scenarios"], [])
        self.assertIn("empty_reason", radar)

    def test_stable_id_survives_state_change_and_duplicates_are_removed(self):
        first = build_watchlist(
            cutoff_utc=1795508100,
            symbols={"EURUSD": symbol(analysis={"ict3": {"events": [event()]}})},
            previous=None)
        second = build_watchlist(
            cutoff_utc=1795511700,
            symbols={"EURUSD": symbol(analysis={"ict3": {"events": [
                event(state="RETESTING_POI", state_time=1795509000,
                      level=1.20001),
                event(state="RETESTING_POI", state_time=1795509000,
                      level=1.20001),
            ]}})},
            previous=first)

        self.assertEqual(len(second["scenarios"]), 1)
        self.assertEqual(first["scenarios"][0]["id"], second["scenarios"][0]["id"])
        self.assertEqual(second["scenarios"][0]["current_state"], "RETESTING_POI")

    def test_future_closed_bar_is_not_visible_at_earlier_cutoff(self):
        future = event(observed=1795511700, state="RETESTING_POI")
        radar = build_watchlist(
            cutoff_utc=1795508100,
            symbols={"EURUSD": symbol(analysis={"ict3": {"events": [future]}})})

        self.assertEqual(radar["scenarios"], [])

    def test_stale_or_missing_feed_never_invalidates_a_scenario(self):
        radar = build_watchlist(
            cutoff_utc=1795508100,
            symbols={"EURUSD": symbol(freshness_status="STALE_FEED",
                                      last_closed=1795480000,
                                      coverage_present=False,
                                      analysis={"ict3": {"events": [event()]}})})

        self.assertEqual(len(radar["scenarios"]), 1)
        self.assertNotEqual(radar["scenarios"][0]["invalidation"], "BREAK_INVALIDATED")
        self.assertEqual(radar["symbols"]["EURUSD"]["freshness"], "STALE_FEED")
        self.assertFalse(radar["symbols"]["EURUSD"]["coverage"]["present"])

    def test_expired_scenario_is_not_ranked(self):
        old = event(observed=1795508100 - 86500)
        old["state_time"] = 1795508100 - 86500
        radar = build_watchlist(
            cutoff_utc=1795508100,
            symbols={"EURUSD": symbol(analysis={"ict3": {"events": [old]}})})

        self.assertEqual(radar["scenarios"], [])
        self.assertEqual(radar["empty_reason"], "no_qualifying_scenarios")

    def test_valid_expiry_is_one_session_from_state_time(self):
        radar = build_watchlist(
            cutoff_utc=1795508100,
            symbols={"EURUSD": symbol(analysis={"ict3": {"events": [event()]}})})

        self.assertEqual(radar["scenarios"][0]["expiry_utc"],
                         1795500000 + 86400)

    def test_invalidated_state_is_excluded_and_reported_as_change(self):
        previous = build_watchlist(
            cutoff_utc=1795508100,
            symbols={"EURUSD": symbol(analysis={"ict3": {"events": [event()]}})})
        radar = build_watchlist(
            cutoff_utc=1795511700,
            previous=previous,
            symbols={"EURUSD": symbol(analysis={"ict3": {"events": [
                event(state="POI_INVALID")]}})})

        self.assertEqual(radar["scenarios"], [])
        self.assertTrue(any(change["change"] == "NO_LONGER_ACTIVE"
                            for change in radar["changes"]))

    def test_xauusd_gap_is_reported_when_not_in_auto_watch(self):
        radar = build_watchlist(
            cutoff_utc=1795508100,
            symbols={"XAUUSD": symbol(feed_supported=True, auto_watch=False)})

        self.assertTrue(any(gap["symbol"] == "XAUUSD" and
                            gap["reason"] == "NOT_IN_AUTO_WATCH"
                            for gap in radar["gaps"]))

    def test_missing_fvg_context_is_not_exposed_not_reconstructed(self):
        radar = build_watchlist(
            cutoff_utc=1795508100,
            symbols={"EURUSD": symbol(analysis={"ict3": {"events": [event()]}})})

        self.assertEqual(radar["symbols"]["EURUSD"]["fvg_lifecycle"]["status"], "NOT_EXPOSED")
        self.assertEqual(radar["symbols"]["EURUSD"]["fvg_lifecycle"]["original_zone"], None)

    def test_exposed_fvg_separates_original_unfilled_and_historical_revisit(self):
        ctx = {"by_tf": {"H1": {
            "inside_original": [{
                "id": "FVG_H1_2_BULL", "low": 200.0, "high": 220.0,
                "lifecycle": {"state": "PARTIALLY_MITIGATED",
                              "remaining": {"low": 200.0, "high": 205.0}}},
            ],
            "candle_only_overlaps": [{
                "id": "FVG_H1_1_BEAR", "low": 100.0, "high": 110.0,
                "lifecycle": {"state": "FULLY_FILLED"}},
            ],
        }}}
        radar = build_watchlist(
            cutoff_utc=1795508100,
            symbols={"EURUSD": symbol(fvg_context=ctx,
                                      analysis={"ict3": {"events": [event()]}})})

        life = radar["symbols"]["EURUSD"]["fvg_lifecycle"]
        self.assertEqual(life["status"], "EXPOSED")
        self.assertEqual(life["original_zone"]["zone_id"], "FVG_H1_2_BULL")
        self.assertEqual(life["unfilled_segment"], {"low": 200.0, "high": 205.0})
        self.assertEqual(life["historical_revisit"]["state"], "FULLY_FILLED")
        self.assertFalse(life["historical_revisit"]["signal"])

    def test_replay_manifest_fixtures_use_prior_cut_as_baseline(self):
        import json
        from pathlib import Path

        root = Path(__file__).resolve().parent / "reports/ict3_london/snapshots"
        targets = ("EURUSD", "EURCAD", "XAUUSD")

        def load(day):
            base = root / day / "london_0815"
            manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
            rows = {}
            for name in targets:
                cutoff = manifest["snapshot_cutoff_utc"]
                analysis = {
                    "status": "WAIT_CONTEXT",
                    "context_reason": "snapshot_fixture",
                    "asof": cutoff,
                    "latest_closed": cutoff,
                    "ict3": {
                        "mode": "OBSERVE_ONLY_NO_ORDER",
                        "events": [event(
                            event_id=f"evt_{day}_{name}",
                            symbol=name,
                            observed=cutoff,
                            state_time=cutoff,
                        )],
                    },
                }
                rows[name] = symbol(
                    analysis=analysis,
                    freshness_status="FRESH",
                    last_closed=cutoff,
                    coverage_present=True,
                    auto_watch=name != "XAUUSD",
                    fvg_context=None)
            return manifest, rows

        m23, rows23 = load("2026-11-23")
        m24, rows24 = load("2026-11-24")
        first = build_watchlist(cutoff_utc=m23["snapshot_cutoff_utc"], symbols=rows23,
                                previous=None, source="snapshot")
        second = build_watchlist(cutoff_utc=m24["snapshot_cutoff_utc"], symbols=rows24,
                                 previous=first, source="snapshot")

        self.assertEqual(first["cutoff_utc_iso"], "2026-11-23T08:15:00Z")
        self.assertEqual(second["cutoff_utc_iso"], "2026-11-24T08:15:00Z")
        self.assertEqual(second["baseline"]["status"], "AVAILABLE")
        self.assertEqual(second["baseline"]["cutoff_utc"], m23["snapshot_cutoff_utc"])
        for name in targets:
            self.assertIn(name, second["symbols"])
            self.assertIn(second["symbols"][name]["freshness"],
                          {"FRESH", "PARTIAL_FEED"})
        self.assertTrue(any(gap["symbol"] == "XAUUSD" for gap in second["gaps"]))
        self.assertLessEqual(len(second["scenarios"]), 3)
        self.assertTrue(all(not row["entry_authorized"] for row in second["scenarios"]))


    def test_broker_clock_is_converted_to_real_utc(self):
        radar = build_watchlist(
            cutoff_utc=1795508100,
            broker_offset_seconds=7200,
            symbols={"EURUSD": symbol(last_closed=1795515300)})

        self.assertEqual(radar["symbols"]["EURUSD"]["coverage"]["last_closed"], 1795508100)
        self.assertEqual(radar["symbols"]["EURUSD"]["coverage"]["last_closed_utc_iso"],
                         "2026-11-24T08:15:00Z")


if __name__ == "__main__":
    unittest.main()
