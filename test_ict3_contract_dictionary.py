"""Contract checks for the supported D1/H4/H1/M15 ICT3 profile."""
import copy
import json
import unittest

from ict3_contract import (
    AUTHORITY_TIMEFRAMES, CONTRACT_VERSION, EVENT, LOAD, MODE, SCHEMA_VERSION,
    assert_valid, classify_wait, describe, validate,
)


def _event():
    return {
        "event_id": "evt-1", "symbol": "EURUSD", "session_open": 100_000,
        "observed_at": 101_000, "state_time": 101_000, "accept_time": 101_000,
        "level_name": "PDH", "level": 1.1, "direction": 1,
        "force": {}, "link_state": "LINKED_ACCEPTED_BREAK",
        "current_state": "RETESTING_POI", "retest_at": 101_000,
        "poi_candidates": [], "primary_poi": "zone-1",
        "primary_selection_reason": "same_impulse",
        "primary_continuity_status": "CONTIGUOUS",
        "primary_continuity_reason": "confirmed_before_retest",
        "transition_history": [], "window_results": {},
        "observation_windows": [], "pending_evidence": [],
        "wait_reason": "OBSERVATION_ONLY", "entry_authorized": False,
        "mode": MODE,
    }


def payload():
    return {
        "schema_version": SCHEMA_VERSION, "mode": MODE,
        "authority_timeframes": list(AUTHORITY_TIMEFRAMES), "events": [_event()],
        "load": {"frames": list(AUTHORITY_TIMEFRAMES),
                 "load_reason": "SUPPORTED_PROFILE_LOADED"},
    }


class ContractDictionaryTests(unittest.TestCase):
    def test_catalog_is_serializable_and_has_only_terminal_fields(self):
        catalog = describe()
        self.assertEqual(catalog["contract_version"], CONTRACT_VERSION)
        self.assertEqual(catalog["schema_version"], SCHEMA_VERSION)
        self.assertEqual(catalog["sections"].keys(),
                         {"ict3", "event", "load", "transition"})
        self.assertTrue(json.loads(json.dumps(catalog)))
        self.assertNotIn("confirmation_state", EVENT)
        self.assertNotIn("coverage", LOAD)

    def test_supported_payload_validates_and_classifies_m15_retest(self):
        block = payload()
        assert_valid(block, cutoff=101_000)
        self.assertEqual(classify_wait(block), "M15_RETEST_OBSERVED")

    def test_validator_rejects_unknown_profile_and_disallowed_fields(self):
        broken = copy.deepcopy(payload())
        broken["load"]["frames"] = ["D1", "H4", "H1", "M15", "unsupported"]
        broken["events"][0]["entry_authorized"] = True
        broken["events"][0]["defense_at"] = 101_000
        issues = validate(broken, cutoff=101_000)
        self.assertTrue(any("load.frames" in issue for issue in issues))
        self.assertTrue(any("entry_authorized" in issue for issue in issues))
        self.assertIn("ict3.event:evt-1.defense_at: unknown key", issues)

    def test_validator_rejects_removed_lower_timeframe_keys_at_every_level(self):
        cases = (
            ("top", "M5"),
            ("event", "m5_structure_kind"),
            ("event", "m1_structure_kind"),
            ("load", "last_closed_m5"),
            ("load", "last_closed_m1"),
            ("transition", "confirmation_m5"),
        )
        for location, key in cases:
            with self.subTest(location=location, key=key):
                broken = copy.deepcopy(payload())
                if location == "top":
                    broken[key] = True
                elif location == "event":
                    broken["events"][0][key] = True
                elif location == "load":
                    broken["load"][key] = 101_000
                else:
                    broken["events"][0]["transition_history"] = [
                        {"from": "A", "to": "B", "at": 101_000, "reason": "test",
                         key: True},
                    ]
                self.assertTrue(any(f"{key}: unknown key" in issue
                                    for issue in validate(broken, cutoff=101_000)))

    def test_validator_rejects_future_times(self):
        broken = payload()
        broken["events"][0]["retest_at"] = 101_001
        self.assertTrue(any("after cutoff" in issue
                            for issue in validate(broken, cutoff=101_000)))


if __name__ == "__main__":
    unittest.main()
