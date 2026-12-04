import json
import unittest
from pathlib import Path

from repro.replay_csv import replay


ROOT = Path(__file__).resolve().parent
REPLAY_DATA = ROOT / "repro" / "data"
CUTOFF = 1796417100
RECORDED_REPLAY = (
    ROOT / "repro" / "runs" / "package-replay-1" / "eurusd.json"
)


class ReproducibleReplayTests(unittest.TestCase):
    def test_frozen_csv_replay_matches_recorded_output_twice(self):
        outputs = []
        for _ in range(2):
            result = replay(REPLAY_DATA, "EURUSD", CUTOFF)
            output = json.dumps(
                result, ensure_ascii=False, indent=2, default=str
            ).encode("utf-8")
            outputs.append(output)

        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(
            json.loads(outputs[0].decode("utf-8")),
            json.loads(RECORDED_REPLAY.read_text(encoding="utf-8-sig")),
        )


if __name__ == "__main__":
    unittest.main()
