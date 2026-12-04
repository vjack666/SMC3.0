import hashlib
import unittest
from pathlib import Path
from unittest.mock import patch

from ict import (
    ENGINE_MANIFEST_SHA256,
    REVISION,
    SOURCE,
    _verify_engine_identity,
    engine,
)


class EngineIdentityTests(unittest.TestCase):
    def test_pinned_engine_manifest_validates_before_import(self):
        self.assertEqual(_verify_engine_identity(SOURCE), REVISION)
        manifest = (SOURCE / "integrity_manifest.json").read_bytes()
        normalized = manifest.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        self.assertEqual(hashlib.sha256(normalized).hexdigest(), ENGINE_MANIFEST_SHA256)

        engine.cache_clear()
        self.assertTrue(all(callable(function) for function in engine()))

    def test_revision_marker_must_match_exactly(self):
        original_read_bytes = Path.read_bytes

        def altered_marker(path):
            if path == SOURCE / "REVISION":
                return b"0" * 40 + b"\n"
            return original_read_bytes(path)

        with patch.object(Path, "read_bytes", altered_marker):
            with self.assertRaisesRegex(RuntimeError, "revision marker"):
                _verify_engine_identity(SOURCE)

    def test_engine_file_hash_mismatch_is_rejected(self):
        original_read_bytes = Path.read_bytes
        altered_file = SOURCE / "engine" / "bos" / "structure.py"

        def altered_engine_file(path):
            content = original_read_bytes(path)
            if path == altered_file:
                return content + b"\n# modified\n"
            return content

        with patch.object(Path, "read_bytes", altered_engine_file):
            with self.assertRaisesRegex(RuntimeError, "failed integrity validation"):
                _verify_engine_identity(SOURCE)


if __name__ == "__main__":
    unittest.main()
