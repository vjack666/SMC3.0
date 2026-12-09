"""Negative contract tests: active ICT 3.0 analysis and replay are M15-only LTF."""
import unittest
from unittest.mock import patch

import diario
import ict


class M15OnlyTests(unittest.TestCase):
    def test_profile_has_only_the_four_authoritative_frames(self):
        self.assertEqual(set(ict.PROFILE), {"D1", "H4", "H1", "M15"})
        self.assertEqual(set(ict.SUPPORTED_FRAMES), {"D1", "H4", "H1", "M15"})

    def test_live_reader_rejects_m1_m5_before_connecting(self):
        for frame in ("M1", "M5"):
            with self.subTest(frame=frame), patch.object(ict, "connection") as connect:
                with self.assertRaises(ValueError):
                    ict.read_bars({}, "EURUSD", ("M15", frame))
                connect.assert_not_called()

    def test_closed_frame_rejects_m1_m5(self):
        for frame in ("M1", "M5"):
            with self.subTest(frame=frame), self.assertRaises(ValueError):
                ict.closed_frame((), frame)

    def test_cached_analysis_rejects_m1_m5_as_selected_or_replayed_input(self):
        valid_history = tuple((tf, ()) for tf in ict.PROFILE)
        for frame in ("M1", "M5"):
            with self.subTest(selected=frame), patch.object(ict, "engine") as engine:
                with self.assertRaises(ValueError):
                    ict.analyze_cached(valid_history, frame)
                engine.assert_not_called()
            invalid_history = (*valid_history, (frame, ()))
            with self.subTest(history=frame), patch.object(ict, "engine") as engine:
                with self.assertRaises(ValueError):
                    ict.analyze_cached(invalid_history, "M15")
                engine.assert_not_called()

    def test_http_chart_and_bar_analyzer_reject_m1_m5_before_mt5(self):
        for frame in ("M1", "M5"):
            with self.subTest(chart=frame), patch.object(ict, "read_bars") as reader:
                with self.assertRaises(ValueError):
                    ict.ict_chart({}, "EURUSD", frame)
                reader.assert_not_called()
            with self.subTest(analyzer=frame):
                with self.assertRaises(ValueError):
                    ict.analyze_bars("EURUSD", frame, None)
            with self.subTest(diario_chart=frame), patch.object(diario, "connection") as connect:
                with self.assertRaises(ValueError):
                    diario.chart({}, "EURUSD", frame)
                connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
