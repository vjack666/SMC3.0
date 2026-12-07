"""Validation of persisted monitor state before server restart recovery."""
from datetime import datetime, timezone
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from motor_smc.servicio import MarketPanel


NOW = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)


def state_at(cutoff, *, checkpoint=None):
    radar = {
        "mode": "OBSERVE_ONLY_NO_ORDER",
        "entry_authorized": False,
        "broker_clock_offset_seconds": 0,
        "scenarios": [],
    }
    return {
        "schema_version": "ict3.monitor-state/1.0",
        "radar": radar,
        "radar_cutoff": cutoff,
        "processing_checkpoints": checkpoint or {},
    }


class MonitorStateValidationTests(unittest.TestCase):
    def test_rejects_small_cutoff_and_does_not_overwrite_file(self):
        saved = state_at(10, checkpoint={"EURUSD": 10})
        with patch("motor_smc.servicio.read_json", return_value=saved), \
                patch("motor_smc.servicio.save_json") as save:
            panel = MarketPanel(notices=Mock(), clock=lambda: NOW,
                                state_path=Path("existing-monitor-state.json"))

        self.assertIsNone(panel.radar)
        self.assertIsNone(panel.radar_cutoff)
        self.assertEqual(panel.processing_checkpoints, {})
        save.assert_not_called()
        self.assertEqual(saved["radar_cutoff"], 10)

    def test_rejects_expired_radar_but_keeps_valid_processing_checkpoint(self):
        cutoff = int(NOW.timestamp()) - 86401
        saved = state_at(cutoff, checkpoint={"EURUSD": cutoff})
        with patch("motor_smc.servicio.read_json", return_value=saved):
            panel = MarketPanel(notices=Mock(), clock=lambda: NOW,
                                state_path=Path("existing-monitor-state.json"))

        self.assertIsNone(panel.radar)
        self.assertEqual(panel.processing_checkpoints["EURUSD"], cutoff)

    def test_restores_recent_observe_only_radar_and_checkpoint(self):
        cutoff = int(NOW.timestamp()) - 60
        saved = state_at(cutoff, checkpoint={"EURUSD": cutoff - 900})
        with patch("motor_smc.servicio.read_json", return_value=saved):
            panel = MarketPanel(notices=Mock(), clock=lambda: NOW,
                                state_path=Path("existing-monitor-state.json"))

        self.assertIsNotNone(panel.radar)
        self.assertTrue(panel.restored_radar)
        self.assertEqual(panel.radar_cutoff, cutoff)
        self.assertEqual(panel.processing_checkpoints["EURUSD"], cutoff - 900)


if __name__ == "__main__":
    unittest.main()
