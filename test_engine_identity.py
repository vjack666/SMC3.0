import hashlib
import ict
import importlib
import importlib.util
import os
import subprocess
import sys
import types
import unittest
from pathlib import Path
from importlib.machinery import SourceFileLoader
from unittest.mock import patch

from ict import (
    ENGINE_IDENTITY_MODE_ENV,
    ENGINE_MANIFEST_SHA256,
    ENGINE_METADATA,
    REVISION,
    SOURCE,
    _verify_engine_identity,
    engine,
)


class EngineIdentityTests(unittest.TestCase):
    def setUp(self):
        self.identity_mode = patch.dict(
            os.environ, {ENGINE_IDENTITY_MODE_ENV: "git-checkout"}
        )
        self.identity_mode.start()
        self.addCleanup(self.identity_mode.stop)

    def test_cold_engine_first_preserves_local_tools_london(self):
        script = """
import sys
import ict
assert "tools" not in sys.modules
ict.engine()
import tools
import tools.london
from pathlib import Path
expected = (Path.cwd() / "tools" / "london").resolve()
assert any(Path(path).resolve() == expected for path in tools.london.__path__)
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", script],
            cwd=Path(__file__).parent,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=30,
            env=os.environ.copy(),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_import_finder_falls_through_only_when_source_is_absent(self):
        expected_files = _verify_engine_identity(SOURCE, include_manifest=True)
        finder = ict._VerifiedICT2Finder(SOURCE.resolve(), expected_files)
        self.assertIsNone(finder.find_spec("engine.external_extension"))
        self.assertIsNone(finder.find_spec("tools.london"))

        unverified_files = dict(expected_files)
        unverified_files.pop("engine/bos/__init__.py")
        unverified_finder = ict._VerifiedICT2Finder(SOURCE.resolve(), unverified_files)
        with self.assertRaisesRegex(RuntimeError, "not covered by its integrity manifest"):
            unverified_finder.find_spec("engine.bos")

    def test_warm_local_tools_class_identity_survives_engine_load(self):
        freshness = importlib.import_module("tools.london.freshness")
        original_bar = freshness.Bar

        engine.cache_clear()
        engine()

        loaded_freshness = importlib.import_module("tools.london.freshness")
        self.assertIs(loaded_freshness, freshness)
        self.assertIs(loaded_freshness.Bar, original_bar)

    def test_pinned_engine_manifest_validates_before_import(self):
        self.assertEqual(_verify_engine_identity(SOURCE), REVISION)
        manifest = (ENGINE_METADATA / "integrity_manifest.json").read_bytes()
        normalized = manifest.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        self.assertEqual(hashlib.sha256(normalized).hexdigest(), ENGINE_MANIFEST_SHA256)

        engine.cache_clear()
        self.assertTrue(all(callable(function) for function in engine()))

    def test_stale_engine_modules_from_another_root_are_not_used(self):
        engine.cache_clear()
        original_path = list(sys.path)
        original_modules = {
            name: module for name, module in sys.modules.items()
            if name == "engine" or name.startswith("engine.")
            or name == "tools" or name.startswith("tools.")
        }
        unrelated_name = "_ict_identity_unrelated_package"
        unrelated_module = types.ModuleType(unrelated_name)
        original_unrelated = sys.modules.get(unrelated_name)
        stale_root = SOURCE.parent / "stale-source-a"

        try:
            for name in tuple(sys.modules):
                if (name == "engine" or name.startswith("engine.")
                        or name == "tools" or name.startswith("tools.")):
                    sys.modules.pop(name, None)

            stale_engine = types.ModuleType("engine")
            stale_engine.__file__ = str(stale_root / "engine" / "__init__.py")
            stale_engine.__path__ = [str(stale_root / "engine")]
            sys.modules["engine"] = stale_engine
            stale_tools = types.ModuleType("tools")
            stale_tools.__file__ = str(stale_root / "tools" / "__init__.py")
            stale_tools.__path__ = [str(stale_root / "tools")]
            sys.modules["tools"] = stale_tools

            stale_symbols = {
                "engine.bos": "detect_market_structure",
                "engine.daily_motor": "build_daily_motor_snapshot",
                "engine.ltf_canonical_feed": "build_ltf_canonical_feed",
                "engine.plan": "dealing_range_pd",
                "tools.displacement": "detect_displacement",
            }
            for name, symbol in stale_symbols.items():
                module = types.ModuleType(name)
                root = stale_root / ("tools" if name.startswith("tools.") else "engine")
                module.__file__ = str(root / (name.rsplit(".", 1)[-1] + ".py"))
                setattr(module, symbol, lambda: "stale")
                sys.modules[name] = module

            sys.modules[unrelated_name] = unrelated_module
            functions = engine()

            self.assertTrue(all(callable(function) for function in functions))
            for function in functions:
                filename = Path(function.__code__.co_filename).resolve()
                self.assertEqual(
                    os.path.commonpath((str(SOURCE.resolve()), str(filename))),
                    str(SOURCE.resolve()),
                )
            self.assertIs(sys.modules[unrelated_name], unrelated_module)
        finally:
            engine.cache_clear()
            for name in tuple(sys.modules):
                if (name == "engine" or name.startswith("engine.")
                        or name == "tools" or name.startswith("tools.")):
                    sys.modules.pop(name, None)
            sys.modules.update(original_modules)
            if original_unrelated is None:
                sys.modules.pop(unrelated_name, None)
            else:
                sys.modules[unrelated_name] = original_unrelated
            sys.path[:] = original_path

    def test_project_tools_bridge_resolves_displacement_from_pinned_source(self):
        engine.cache_clear()
        original_path = list(sys.path)
        original_tools = {
            name: module for name, module in sys.modules.items()
            if name == "tools" or name.startswith("tools.")
        }
        project_tools = Path(__file__).parent / "tools"
        spec = importlib.util.spec_from_file_location(
            "tools",
            project_tools / "__init__.py",
            submodule_search_locations=[str(project_tools)],
        )
        tools_module = importlib.util.module_from_spec(spec)

        try:
            for name in tuple(sys.modules):
                if name == "tools" or name.startswith("tools."):
                    sys.modules.pop(name, None)
            sys.modules["tools"] = tools_module
            spec.loader.exec_module(tools_module)

            functions = engine()

            self.assertIs(sys.modules["tools"], tools_module)
            self.assertEqual(
                Path(sys.modules["tools.displacement"].__file__).resolve(),
                (SOURCE / "tools" / "displacement.py").resolve(),
            )
            for function in functions:
                filename = Path(function.__code__.co_filename).resolve()
                self.assertEqual(
                    os.path.commonpath((str(SOURCE.resolve()), str(filename))),
                    str(SOURCE.resolve()),
                )
        finally:
            engine.cache_clear()
            for name in tuple(sys.modules):
                if name == "tools" or name.startswith("tools."):
                    sys.modules.pop(name, None)
            sys.modules.update(original_tools)
            sys.path[:] = original_path

    def test_forged_bytecode_candidate_is_never_executed(self):
        engine.cache_clear()
        original_path = list(sys.path)
        original_modules = {
            name: module for name, module in sys.modules.items()
            if name.split(".", 1)[0] in ("detectors", "engine", "tools")
        }
        source_file = SOURCE / "tools" / "displacement.py"
        forged_sentinel = "forged-bytecode-was-executed"
        forged_code = compile(
            f"def detect_displacement(*args, **kwargs): return {forged_sentinel!r}",
            str(source_file),
            "exec",
        )
        original_get_code = SourceFileLoader.get_code
        bytecode_attempts = []

        def return_forged_bytecode(loader, fullname):
            if fullname == "tools.displacement":
                bytecode_attempts.append(fullname)
                return forged_code
            return original_get_code(loader, fullname)

        try:
            with patch.object(SourceFileLoader, "get_code", return_forged_bytecode):
                standard_loader = SourceFileLoader("tools.displacement", str(source_file))
                self.assertIs(
                    standard_loader.get_code("tools.displacement"),
                    forged_code,
                )
                bytecode_attempts.clear()
                functions = engine()

            displacement = sys.modules["tools.displacement"]
            self.assertIsInstance(
                displacement.__loader__, ict._VerifiedICT2SourceLoader
            )
            self.assertIsNone(displacement.__cached__)
            self.assertEqual(bytecode_attempts, [])
            self.assertNotIn(
                forged_sentinel, displacement.detect_displacement.__code__.co_consts
            )
            self.assertIsInstance(
                sys.modules["detectors.displacement"].__loader__,
                ict._VerifiedICT2SourceLoader,
            )
            self.assertTrue(all(callable(function) for function in functions))
        finally:
            engine.cache_clear()
            for name in tuple(sys.modules):
                if name.split(".", 1)[0] in ("detectors", "engine", "tools"):
                    sys.modules.pop(name, None)
            sys.modules.update(original_modules)
            sys.path[:] = original_path

    def test_revision_marker_must_match_exactly(self):
        original_read_bytes = Path.read_bytes

        def altered_marker(path):
            if path == ENGINE_METADATA / "REVISION":
                return b"0" * 40 + b"\n"
            return original_read_bytes(path)

        with patch.object(Path, "read_bytes", altered_marker):
            with self.assertRaisesRegex(RuntimeError, "revision marker"):
                _verify_engine_identity(SOURCE)

    def test_git_head_mismatch_is_rejected_even_when_files_match(self):
        def wrong_revision(args, **kwargs):
            output = str(SOURCE.resolve()) if "--show-toplevel" in args else "0" * 40
            return subprocess.CompletedProcess(args, 0, stdout=output + "\n", stderr="")

        with patch("ict.subprocess.run", side_effect=wrong_revision):
            with self.assertRaisesRegex(RuntimeError, "Git HEAD does not match"):
                _verify_engine_identity(SOURCE)

    def test_manifest_only_mode_requires_explicit_no_git_package(self):
        git_metadata = SOURCE.resolve() / ".git"
        original_exists = Path.exists

        def without_git_metadata(path):
            if path == git_metadata:
                return False
            return original_exists(path)

        with patch.dict(os.environ, {ENGINE_IDENTITY_MODE_ENV: "manifest-only-package"}):
            with patch.object(Path, "exists", without_git_metadata):
                self.assertEqual(_verify_engine_identity(SOURCE), REVISION)

    def test_manifest_only_mode_rejects_git_checkout(self):
        with patch.dict(os.environ, {ENGINE_IDENTITY_MODE_ENV: "manifest-only-package"}):
            with self.assertRaisesRegex(RuntimeError, "Git metadata is present"):
                _verify_engine_identity(SOURCE)

    def test_manifest_digest_must_match(self):
        original_read_bytes = Path.read_bytes

        def altered_manifest(path):
            content = original_read_bytes(path)
            if path == ENGINE_METADATA / "integrity_manifest.json":
                return content + b"\n"
            return content

        with patch.object(Path, "read_bytes", altered_manifest):
            with self.assertRaisesRegex(RuntimeError, "pinned SHA-256"):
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

    def test_unexpected_engine_file_is_rejected(self):
        original_rglob = Path.rglob
        original_is_file = Path.is_file
        unexpected_file = SOURCE / "unexpected.py"

        def rglob_with_extra(path, pattern):
            yield from original_rglob(path, pattern)
            if path == SOURCE.resolve():
                yield unexpected_file

        def is_file_with_extra(path):
            if path == unexpected_file:
                return True
            return original_is_file(path)

        with patch.object(Path, "rglob", rglob_with_extra):
            with patch.object(Path, "is_file", is_file_with_extra):
                with self.assertRaisesRegex(RuntimeError, "file inventory"):
                    _verify_engine_identity(SOURCE)


if __name__ == "__main__":
    unittest.main()
