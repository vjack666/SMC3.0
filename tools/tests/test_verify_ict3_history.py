import csv
import hashlib
import json
from pathlib import Path

import pytest

from tools.verify_ict3_history import PERIODS, SCHEMA, broker_time, series_stats, verify_archive


def _build_archive(root: Path, source="MT5"):
    symbol = "EURUSD" if source == "MT5" else "UKOUSD"
    instrument = None if source == "MT5" else "brentcmdusd"
    base = 1767225600  # 2026-01-01T00:00:00Z
    coverage = []
    for timeframe, period in PERIODS.items():
        provider_dir = root / "2026" / "01" / source
        provider_dir.mkdir(parents=True, exist_ok=True)
        path = provider_dir / f"{symbol}_{timeframe}.csv"
        fields = (("time_mt5_epoch", "time_mt5_clock", "open", "high", "low", "close",
                   "tick_volume", "spread", "real_volume") if source == "MT5" else
                  ("time_epoch", "timestamp_ms", "time_utc", "open", "high", "low", "close"))
        epochs = [base, base + period]
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            for epoch in epochs:
                if source == "MT5":
                    writer.writerow({"time_mt5_epoch": epoch, "time_mt5_clock": broker_time(epoch),
                                     "open": 10, "high": 12, "low": 9, "close": 11,
                                     "tick_volume": 1, "spread": 0, "real_volume": 1})
                else:
                    writer.writerow({"time_epoch": epoch, "timestamp_ms": epoch * 1000,
                                     "time_utc": broker_time(epoch) + "Z", "open": 10,
                                     "high": 12, "low": 9, "close": 11})
        relative = path.relative_to(root).as_posix()
        data = path.read_bytes()
        stats, _ = series_stats(epochs, period, source)
        entry = {"source": source, "symbol": symbol, "timeframe": timeframe,
                 "path": relative, "sha256": hashlib.sha256(data).hexdigest(), **stats}
        if instrument:
            entry.update(instrument=instrument, timestamp_basis="UTC")
        coverage.append(entry)
        coverage.append({**{key: value for key, value in entry.items() if key not in {"path", "sha256"}},
                         "path": None, "partition": "TOTAL"})

    manifest = {
        "schema": SCHEMA,
        "created_at_utc": "2026-12-09T12:00:00Z",
        "timeframes": list(PERIODS),
        "sources": {"MT5": {"server": "MetaQuotes-Demo"}, "Dukascopy": {"package": "test"}},
        "universe": {"catalog_symbols": 1, "mt5_symbols": int(source == "MT5"),
                     "fallbacks": {} if source == "MT5" else
                     {symbol: {"instrument": instrument, "source": "Dukascopy"}}},
        "coverage": coverage,
    }
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return root


@pytest.mark.parametrize("source", ["MT5", "Dukascopy"])
def test_valid_provider_archive_preserves_provider_and_unverified_time_semantics(tmp_path, source):
    archive = _build_archive(tmp_path, source)

    report = verify_archive(archive)

    assert report["integrity"] == "PASS"
    assert report["provider_series"] == {source: 4}
    assert report["verified_rows"] == 8
    assert report["replay_utc_eligibility"] == "REVIEW_REQUIRED"
    assert report["gap_classification_status"] == "REVIEW_REQUIRED_NO_VERSIONED_PROVIDER_CALENDAR"


def test_bom_manifest_and_reordered_json_are_parsed_without_losing_exact_manifest_hash(tmp_path):
    archive = _build_archive(tmp_path)
    manifest_path = archive / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_path.write_bytes(b"\xef\xbb\xbf" + json.dumps(manifest, sort_keys=True).encode("utf-8"))

    report = verify_archive(archive)

    assert report["integrity"] == "PASS"
    assert report["manifest_sha256"] == hashlib.sha256(manifest_path.read_bytes()).hexdigest()


def test_repeated_verification_is_deterministic(tmp_path):
    archive = _build_archive(tmp_path)

    assert verify_archive(archive) == verify_archive(archive)


def test_tampered_partition_fails_sha256_validation(tmp_path):
    archive = _build_archive(tmp_path)
    partition = next(archive.glob("2026/01/MT5/*.csv"))
    partition.write_bytes(partition.read_bytes() + b"\n")

    report = verify_archive(archive)

    assert report["integrity"] == "FAIL"
    assert any("SHA-256 mismatch" in issue for issue in report["issues"])


def test_invalid_ohlc_fails_partition_validation(tmp_path):
    archive = _build_archive(tmp_path)
    partition = next(archive.glob("2026/01/MT5/*.csv"))
    text = partition.read_text(encoding="utf-8")
    partition.write_text(text.replace(",10,12,9,11,", ",10,8,9,11,"), encoding="utf-8")
    manifest_path = archive / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entry = next(row for row in manifest["coverage"] if row.get("path"))
    entry["sha256"] = hashlib.sha256(partition.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    report = verify_archive(archive)

    assert report["integrity"] == "FAIL"
    assert any("invalid OHLC" in issue for issue in report["issues"])


def test_dukascopy_entry_with_non_utc_attribution_fails(tmp_path):
    archive = _build_archive(tmp_path, "Dukascopy")
    manifest_path = archive / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["coverage"][0]["timestamp_basis"] = "broker_clock"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    report = verify_archive(archive)

    assert report["integrity"] == "FAIL"
    assert any("invalid Dukascopy attribution or timestamp basis" in issue
               for issue in report["issues"])


@pytest.mark.parametrize("field,value,expected", [
    ("timestamp_ms", "1", "millisecond timestamp mismatch"),
    ("time_utc", "2026-01-01T00:00:00", "timestamp, partition month or timeframe grid mismatch"),
])
def test_dukascopy_timestamp_fields_are_independently_checked(tmp_path, field, value, expected):
    archive = _build_archive(tmp_path, "Dukascopy")
    partition = next(archive.glob("2026/01/Dukascopy/*.csv"))
    rows = list(csv.DictReader(partition.open(encoding="utf-8")))
    fields = list(rows[0])
    rows[0][field] = value
    with partition.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    manifest_path = archive / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    relative = partition.relative_to(archive).as_posix()
    next(entry for entry in manifest["coverage"] if entry.get("path") == relative)["sha256"] = (
        hashlib.sha256(partition.read_bytes()).hexdigest())
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    report = verify_archive(archive)

    assert report["integrity"] == "FAIL"
    assert any(expected in issue for issue in report["issues"])


def test_summary_mismatch_in_total_is_not_silently_normalized(tmp_path):
    archive = _build_archive(tmp_path, "Dukascopy")
    manifest_path = archive / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    total = next(entry for entry in manifest["coverage"]
                 if entry.get("partition") == "TOTAL" and entry["timeframe"] == "D1")
    total["largest_gap_seconds"] = 0
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    report = verify_archive(archive)

    assert report["integrity"] == "FAIL"
    assert any("TOTAL differs in largest_gap_seconds" in issue for issue in report["issues"])


def test_declared_mt5_inventory_mismatch_fails(tmp_path):
    archive = _build_archive(tmp_path)
    manifest_path = archive / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["universe"]["mt5_symbols"] = 0
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    report = verify_archive(archive)

    assert report["integrity"] == "FAIL"
    assert any("MT5 symbol inventory differs" in issue for issue in report["issues"])


def test_dukascopy_candle_not_closed_at_manifest_time_is_excluded_from_replay(tmp_path):
    archive = _build_archive(tmp_path, "Dukascopy")
    manifest_path = archive / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["created_at_utc"] = "2026-01-01T05:00:00Z"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    report = verify_archive(archive)

    assert report["integrity"] == "PASS"
    assert report["replay_utc_eligibility"] == "INELIGIBLE"
    assert report["closed_candle_eligibility_by_provider"]["Dukascopy"] == "INELIGIBLE_OPEN_CANDLES"
    assert any(row["timeframe"] == "H4" for row in report["open_candles_at_manifest_creation"])


def test_observed_gaps_are_counted_without_claiming_session_calendar_classification():
    period = PERIODS["M15"]
    stats, gaps = series_stats([100 * period, 101 * period, 103 * period], period)

    assert stats["gaps_over_one_bar"] == 1
    assert stats["largest_gap_seconds"] == 2 * period
    assert gaps == [(101 * period, 103 * period)]


def _add_source_evidence(archive, collector_path, collector_sha):
    (archive / "provider_registry.json").write_text(json.dumps({
        "providers": [{"provider_id": "MT5",
                       "adapter": "MetaTrader5 Python API copy_rates_range",
                       "timestamp_basis": "UTC Unix epoch per vendor documentation"}],
    }), encoding="utf-8")
    (archive / "source_provenance.json").write_text(json.dumps({
        "provider_sessions": [{"provider": "MT5", "time_basis": "UTC per vendor documentation"}],
        "source_tree": {"collector_path": str(collector_path), "collector_sha256": collector_sha},
    }), encoding="utf-8")


def test_mt5_copy_rates_range_utc_semantics_are_separate_from_declared_time_basis(tmp_path):
    archive = _build_archive(tmp_path / "archive")
    collector = tmp_path / "collector.py"
    collector.write_bytes(b"collector-source-v1\n")
    expected = hashlib.sha256(collector.read_bytes()).hexdigest()
    _add_source_evidence(archive, collector, expected)

    report = verify_archive(archive)

    assert report["source_provenance"]["api_time_semantics"] == "VENDOR_DOCUMENTED_UTC"
    assert report["source_provenance"]["declared_time_basis_status"] == "CONSISTENT_WITH_VENDOR_API"
    assert "UTC per vendor documentation" in report["source_provenance"]["declared_mt5_time_basis"]["source_provenance"]
    assert report["source_provenance"]["collector_bytes_status"] == "MATCH"
    assert report["code_provenance_certification"] == "PASS"
    assert report["replay_utc_eligibility"] == "REVIEW_REQUIRED"
    assert report["gap_classification_status"] == "REVIEW_REQUIRED_NO_VERSIONED_PROVIDER_CALENDAR"


def test_missing_collector_bytes_fail_closed_for_code_provenance(tmp_path):
    archive = _build_archive(tmp_path / "archive")
    missing = tmp_path / "missing_collector.py"
    _add_source_evidence(archive, missing, "0ff364831cce02b3513d274fff7b680339d13dd8589340bac8f81058c7c7c3ea")

    report = verify_archive(archive)

    assert report["source_provenance"]["api_time_semantics"] == "VENDOR_DOCUMENTED_UTC"
    assert report["source_provenance"]["collector_bytes_status"] == "COLLECTOR_BYTES_MISSING"
    assert report["code_provenance_certification"] == "FAIL_CLOSED"
    assert report["replay_utc_eligibility"] == "REVIEW_REQUIRED"


def test_collector_hash_mismatch_fails_closed_without_changing_archive_integrity(tmp_path):
    archive = _build_archive(tmp_path / "archive")
    collector = tmp_path / "collector.py"
    collector.write_bytes(b"collector-source-actual\n")
    _add_source_evidence(archive, collector, "0ff364831cce02b3513d274fff7b680339d13dd8589340bac8f81058c7c7c3ea")

    report = verify_archive(archive)

    assert report["integrity"] == "PASS"
    assert report["source_provenance"]["collector_bytes_status"] == "HASH_MISMATCH"
    assert report["source_provenance"]["collector_observed_sha256"] == hashlib.sha256(collector.read_bytes()).hexdigest()
    assert report["code_provenance_certification"] == "FAIL_CLOSED"
    assert report["session_calendar_validation"] == "REVIEW_REQUIRED_NO_VERSIONED_PROVIDER_CALENDAR"


def test_vendor_utc_semantics_do_not_override_contradictory_archive_declaration(tmp_path):
    archive = _build_archive(tmp_path / "archive")
    collector = tmp_path / "collector.py"
    collector.write_bytes(b"collector-source-v1\n")
    expected = hashlib.sha256(collector.read_bytes()).hexdigest()
    _add_source_evidence(archive, collector, expected)
    provenance_path = archive / "source_provenance.json"
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    provenance["provider_sessions"][0]["time_basis"] = "broker local clock"
    provenance_path.write_text(json.dumps(provenance), encoding="utf-8")

    report = verify_archive(archive)

    assert report["source_provenance"]["api_time_semantics"] == "VENDOR_DOCUMENTED_UTC"
    assert report["source_provenance"]["declared_time_basis_status"] == "MISSING_OR_CONTRADICTORY"
    assert report["source_provenance"]["code_provenance_certification"] == "FAIL_CLOSED"
    assert report["code_provenance_certification"] == "FAIL_CLOSED"
    assert report["source_provenance"]["collector_bytes_status"] == "MATCH"
    assert any("contradicts" in issue for issue in report["source_provenance"]["issues"])
