"""M5 replay admission gate contract tests; references are synthetic fixtures."""
import sys
import unittest

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent / "tools" / "london"))

import ict3_oos as oos


class CertifiedReplayGateTests(unittest.TestCase):
    def setUp(self):
        self.m3 = {
            "status": "ACCEPTED",
            "reference_id": "fixture-m3-causal-v1",
            "artifact_sha256": "1" * 64,
            "timeframes": ("D1", "H4", "H1", "M15"),
            "closed_bars": True,
            "no_lookahead": True,
            "classification": "SYNTHETIC_TEST_FIXTURE_NOT_MARKET_EVIDENCE",
        }
        self.b4 = [{
            "status": "ACCEPTED",
            "segment_id": "fixture-b4-segment-v1",
            "provider": "MetaTrader5",
            "symbol": "EURUSD",
            "manifest_sha256": "0" * 64,
            "classification": "SYNTHETIC_TEST_FIXTURE_NOT_MARKET_EVIDENCE",
        }]

    def test_zero_accepted_b4_segments_blocks_before_engine_call(self):
        calls = []
        result = oos.run_certified_market_replay(
            m3_acceptance=self.m3, b4_segments=[],
            replay_engine=lambda **kwargs: calls.append(kwargs))
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("B4_ACCEPTED_SEGMENTS_REQUIRED", result["reason_codes"])
        self.assertFalse(result["replay_started"])
        self.assertEqual(calls, [])

    def test_missing_m3_reference_blocks_even_with_accepted_segment(self):
        calls = []
        result = oos.run_certified_market_replay(
            m3_acceptance=None, b4_segments=self.b4,
            replay_engine=lambda **kwargs: calls.append(kwargs))
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("M3_CAUSAL_ACCEPTANCE_REFERENCE_REQUIRED", result["reason_codes"])
        self.assertFalse(result["replay_started"])
        self.assertEqual(calls, [])

    def test_invalid_causal_reference_blocks_before_engine_call(self):
        calls = []
        invalid = dict(self.m3, no_lookahead=False)
        result = oos.run_certified_market_replay(
            m3_acceptance=invalid, b4_segments=self.b4,
            replay_engine=lambda **kwargs: calls.append(kwargs))
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("M3_CAUSAL_NO_LOOKAHEAD_EVIDENCE_REQUIRED", result["reason_codes"])
        self.assertEqual(calls, [])

    def test_unknown_mt5_symbol_is_rejected_before_engine_call(self):
        calls = []
        unknown = [dict(self.b4[0], symbol="MADEUPUSD")]
        result = oos.run_certified_market_replay(
            m3_acceptance=self.m3, b4_segments=unknown,
            replay_engine=lambda **kwargs: calls.append(kwargs))
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("B4_ACCEPTED_SEGMENTS_REQUIRED", result["reason_codes"])
        self.assertFalse(result["replay_started"])
        self.assertEqual(calls, [])

    def test_narrow_synthetic_positive_gate_calls_engine_once(self):
        calls = []

        def fixture_engine(**kwargs):
            calls.append(kwargs)
            return {"classification": "SYNTHETIC_TEST_FIXTURE_ONLY"}

        result = oos.run_certified_market_replay(
            m3_acceptance=self.m3, b4_segments=self.b4,
            replay_engine=fixture_engine)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason_codes"], ["B4_SYNTHETIC_FIXTURES_NOT_MARKET_EVIDENCE"])
        self.assertFalse(result["replay_started"])
        self.assertEqual(result["accepted_segment_count"], 0)
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
