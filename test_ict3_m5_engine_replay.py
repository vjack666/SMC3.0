"""M5-owned synthetic fixture checks; no historical replay or market feed."""

import unittest
import gzip
import importlib
import json
import sys
import subprocess
import tempfile
import types
from pathlib import Path
from unittest.mock import patch

from tools.ict3_recovery.ict3_m5_fixture import (
    ACTIVE_TIMEFRAMES,
    SYNTHETIC_NOT_MARKET_DATA,
    TIMEFRAME_SECONDS,
    create_fixture,
    raw_engine_rows,
    synthetic_engine_rows,
    require_active_timeframe,
)


def closed_rows(rows, timeframe, cutoff):
    """Mirror closed-frame successor semantics for raw synthetic input rows."""
    seconds = TIMEFRAME_SECONDS[timeframe]
    closed = []
    for row, successor in zip(rows, rows[1:]):
        opened, open_price, high, low, close = row
        closed_at = min(opened + seconds, successor[0])
        if closed_at <= cutoff:
            closed.append({
                "opened_utc": opened,
                "closed_utc": closed_at,
                "open": open_price,
                "high": high,
                "low": low,
                "close": close,
            })
    return tuple(closed)


def capture_view(fixture, rows_by_tf, cutoff):
    """A neutral data view, deliberately not an ICT strategy signal."""
    return {
        "capture_id": fixture.capture_id,
        "cutoff_utc": cutoff,
        "mode": "OBSERVE_ONLY_NO_ORDER",
        "entry_authorized": False,
        "frames": {
            tf: closed_rows(rows_by_tf[tf], tf, cutoff)
            for tf in ACTIVE_TIMEFRAMES
        },
    }


class SyntheticM5FixtureTests(unittest.TestCase):
    def test_fixture_is_deterministic_and_explicitly_synthetic(self):
        first = create_fixture()
        second = create_fixture()
        self.assertEqual(first.canonical_bytes(), second.canonical_bytes())
        self.assertEqual(first.sha256, second.sha256)
        self.assertEqual(first.provenance["classification"], SYNTHETIC_NOT_MARKET_DATA)
        self.assertEqual(set(first.bars), {"D1", "H4", "H1", "M15"})
        self.assertEqual(first.capture_id, "ict3-m5-synthetic-v1")

    def test_closed_prefix_matches_full_capture_at_each_cutoff(self):
        fixture = create_fixture()
        full_rows = raw_engine_rows(fixture)
        cutoffs = sorted({
            fixture.cutoff_utc,
            *(row["opened_utc"] + TIMEFRAME_SECONDS[tf]
              for tf, rows in fixture.bars.items() for row in rows),
        })
        truncated_timeframes = set()
        for cutoff in cutoffs:
            prefix_rows = {}
            for tf, rows in full_rows.items():
                available = [row for row in rows if row[0] <= cutoff]
                successor = next((row for row in rows if row[0] > cutoff), None)
                if successor is not None:
                    available.append(successor)
                prefix_rows[tf] = tuple(available)
                if prefix_rows[tf] != rows:
                    truncated_timeframes.add(tf)
            with self.subTest(cutoff=cutoff):
                prefix = capture_view(fixture, prefix_rows, cutoff)
                whole = capture_view(fixture, full_rows, cutoff)
                self.assertEqual(prefix["frames"], whole["frames"])
                self.assertEqual(prefix["capture_id"], whole["capture_id"])
                self.assertFalse(prefix["entry_authorized"])
                self.assertEqual(prefix["mode"], "OBSERVE_ONLY_NO_ORDER")
                for tf, rows in prefix["frames"].items():
                    self.assertTrue(all(row["closed_utc"] <= cutoff for row in rows))
                    self.assertTrue(all(
                        row["opened_utc"] < row["closed_utc"] <= row["opened_utc"] + TIMEFRAME_SECONDS[tf]
                        for row in rows
                    ))
        self.assertEqual(truncated_timeframes, set(ACTIVE_TIMEFRAMES))

    def test_m5_and_m1_are_rejected_before_data_access(self):
        for timeframe in ("M5", "M1"):
            with self.subTest(timeframe=timeframe):
                with self.assertRaisesRegex(ValueError, "unsupported active timeframe"):
                    require_active_timeframe(timeframe)

    def test_real_capture_exporter_and_renderer_share_one_synthetic_capture(self):
        """Run the pinned motor and real capture/export/render path without MT5."""
        try:
            if "MetaTrader5" not in sys.modules:
                stub = types.ModuleType("MetaTrader5")
                for index, name in enumerate(("M1", "M5", "M15", "H1", "H4", "D1"), 1):
                    setattr(stub, "TIMEFRAME_" + name, index)
                for index, name in enumerate(("DEAL_TYPE_BUY", "DEAL_TYPE_SELL",
                                              "DEAL_ENTRY_OUT", "DEAL_ENTRY_OUT_BY"), 1):
                    setattr(stub, name, index)
                sys.modules["MetaTrader5"] = stub
            ict = importlib.import_module("ict")
            import pandas  # noqa: F401 - capture_profile uses its normal frame adapter.
        except ImportError as exc:
            self.skipTest(f"ICT runtime dependency unavailable in this environment: {exc}")

        from tools.london import export_london

        pin = Path(r"C:\Users\v_jac\.codex\worktrees\ict3-session-runtime\SMC3.0\motor_smc\fuentes\ict2")
        expected_revision = "f453bf2a9d35997cec774048a7ead25237399ac9"
        if not pin.is_dir():
            self.skipTest(f"PINNED_ICT2_UNAVAILABLE: {pin}")
        revision = subprocess.run(
            ["git", "-C", str(pin), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        if revision != expected_revision:
            self.skipTest(f"PINNED_ICT2_REVISION_MISMATCH: {revision}")

        day = "2026-01-07"
        cutoff = export_london.expected_cutoff(day)
        self.assertEqual(set(ict.PROFILE), set(ACTIVE_TIMEFRAMES))
        self.assertEqual(set(export_london.PROFILE), set(ACTIVE_TIMEFRAMES))
        fixture = create_fixture("m5-integration-synthetic-20260107", cutoff)
        complete_rows = synthetic_engine_rows(fixture)

        original_source = ict.SOURCE
        ict.engine.cache_clear()
        ict.SOURCE = pin
        try:
            # The application and ICT2 both use a top-level `tools` package.
            # Import ICT2's regular package first, then extend it with this
            # checkout's session tools so both owners resolve without edits.
            stale_tools = [name for name in sys.modules
                           if name == "tools" or name.startswith("tools.")]
            for name in stale_tools:
                del sys.modules[name]
            loaded = ict.engine()
            pinned_tools = sys.modules["tools"]
            project_tools = str(Path(__file__).resolve().parent / "tools")
            if project_tools not in pinned_tools.__path__:
                pinned_tools.__path__.append(project_tools)
            self.assertEqual(ict.REVISION, expected_revision)
            self.assertEqual(len(loaded), 5)

            def actual_capture(cutoff_value, rows_by_tf):
                with patch.object(ict, "read_bars", return_value=(5, 0.00001, rows_by_tf, ())):
                    capture = ict.capture_profile({}, "EURUSD", cutoff_value)
                # The engine's MT5 UTC API claim does not apply to our injected
                # synthetic bytes, so preserve the source rows but downgrade time provenance.
                capture["time_basis"] = "SYNTHETIC_CLOCK_UNVERIFIED_UTC"
                capture["clock_evidence"] = None
                capture["provider"] = "SYNTHETIC_FIXTURE"
                return capture

            # For two cutoffs, the real pinned analysis from complete source
            # rows must equal the analysis from rows available by that cutoff.
            captures = []
            for test_cutoff in (cutoff - 3600, cutoff):
                prefix_rows = {
                    tf: tuple(row for row in rows if row[0] <= test_cutoff)
                    for tf, rows in complete_rows.items()
                }
                full = actual_capture(test_cutoff, complete_rows)
                prefix = actual_capture(test_cutoff, prefix_rows)
                self.assertEqual(full["candles"], prefix["candles"])
                self.assertEqual(full["analyses"], prefix["analyses"])
                self.assertEqual(full["capture_id"], prefix["capture_id"])
                self.assertEqual(full["engine_revision"], expected_revision)
                self.assertEqual(full["source_revision"], "MetaTrader5.copy_rates_from_pos")
                self.assertTrue(all(
                    bar["closed"] <= test_cutoff
                    for rows in full["candles"].values() for bar in rows
                ))
                captures.append(full)
            full = captures[-1]
            self.assertEqual(set(full["candles"]), set(ACTIVE_TIMEFRAMES))

            engine = types.SimpleNamespace(
                ict_chart=ict.ict_chart,
                capture_profile=lambda settings, symbol, capture_cutoff: actual_capture(
                    capture_cutoff, complete_rows
                ),
                REVISION=ict.REVISION,
                PROFILE=ict.PROFILE,
                BAR_COUNT=ict.BAR_COUNT,
                MT5_SYMBOLS=("EURUSD",),
                CATALOG={},
                config=lambda: {},
                module=ict,
            )
            exported_capture_id = full["capture_id"]
        finally:
            ict.SOURCE = original_source
            ict.engine.cache_clear()

        provenance = json.dumps(
            {"fixture_id": fixture.capture_id, "capture_id": exported_capture_id,
             **fixture.provenance},
            sort_keys=True, separators=(",", ":")
        ).encode()
        with tempfile.TemporaryDirectory(prefix="ict3_m5_fixture_") as temp_dir:
            output = Path(temp_dir) / "snapshot"
            ict.SOURCE = pin
            ict.engine.cache_clear()
            try:
                with patch.object(ict, "read_bars", return_value=(5, 0.00001, complete_rows, ())):
                    _, bundle = export_london.export_snapshot(
                        engine, cutoff=cutoff, london_date=day, out_dir=output,
                        symbols=["EURUSD"], provider="SYNTHETIC_FIXTURE",
                        extra_files={"synthetic_fixture_provenance.json": provenance},
                    )
            finally:
                ict.SOURCE = original_source
                ict.engine.cache_clear()

            prefix = "instruments/EURUSD/"
            if not (output / prefix / "capture.json").is_file():
                self.fail(json.dumps({
                    "exported": bundle["manifest"].get("symbols_exported"),
                    "unavailable": bundle["manifest"].get("symbols_unavailable"),
                    "stale": bundle["manifest"].get("symbols_stale"),
                    "validation": bundle["manifest"].get("validation"),
                }, sort_keys=True))
            capture_doc = json.loads((output / prefix / "capture.json").read_text(encoding="utf-8"))
            render_doc = json.loads((output / prefix / "render_spec.json").read_text(encoding="utf-8"))
            self.assertEqual(capture_doc["time_basis"], "SYNTHETIC_CLOCK_UNVERIFIED_UTC")
            self.assertFalse(capture_doc["real_utc_verified"])
            self.assertEqual(capture_doc["cutoff_engine_clock"], cutoff)
            self.assertEqual(render_doc["cutoff"], cutoff)
            self.assertEqual(capture_doc["capture_id"], full["capture_id"])
            self.assertEqual(render_doc["capture_id"], capture_doc["capture_id"])
            self.assertEqual(capture_doc["engine_revision"], expected_revision)
            self.assertEqual(capture_doc["source_revision"], "MetaTrader5.copy_rates_from_pos")
            self.assertEqual(set(render_doc["charts"]), set(ACTIVE_TIMEFRAMES))
            self.assertTrue(all(
                chart["policy"] == "OBSERVE_ONLY_NO_ORDER"
                for chart in render_doc["charts"].values()
            ))
            self.assertEqual(len([p for p in (output / prefix / "charts").glob("*.png")]), 4)
            provenance_doc = json.loads((output / "synthetic_fixture_provenance.json").read_text(encoding="utf-8"))
            self.assertEqual(provenance_doc["classification"], SYNTHETIC_NOT_MARKET_DATA)
            self.assertEqual(provenance_doc["fixture_id"], fixture.capture_id)
            self.assertEqual(provenance_doc["capture_id"], capture_doc["capture_id"])
            self.assertEqual(provenance_doc["capture_id"], render_doc["capture_id"])
            for timeframe in ACTIVE_TIMEFRAMES:
                sidecar = json.loads(gzip.decompress(
                    (output / prefix / "ohlc" / f"{timeframe}.json.gz").read_bytes()))
                self.assertEqual(sidecar["capture_id"], capture_doc["capture_id"])
                self.assertEqual(sidecar["capture_id"], provenance_doc["capture_id"])
                self.assertEqual(sidecar["time_basis"], capture_doc["time_basis"])
                self.assertEqual(sidecar["bars"], full["candles"][timeframe])
                self.assertEqual(sidecar["provider"], "SYNTHETIC_FIXTURE")
                visible_bars = sidecar["bars"][-100:]
                self.assertEqual(visible_bars, [
                    {"opened": c["open_epoch"], "closed": c["close_epoch"],
                     "open": c["open"], "high": c["high"], "low": c["low"], "close": c["close"]}
                    for c in render_doc["charts"][timeframe]["candles"]
                ])
            event_doc = json.loads((output / prefix / "events.json").read_text(encoding="utf-8"))
            event_ids = {event["event_id"] for event in event_doc["events"]}
            rendered_ids = {marker.get("event_id") for chart in render_doc["charts"].values()
                            for marker in chart["event_markers"]}
            self.assertTrue(event_ids.intersection(rendered_ids))
            self.assertEqual(bundle["manifest"]["engine_mode"], "OBSERVE_ONLY_NO_ORDER")
            self.assertTrue(bundle["manifest"]["validation_ok"])
            self.assertTrue(all(
                event["entry_authorized"] is False for event in event_doc["events"]
            ))


if __name__ == "__main__":
    unittest.main()
