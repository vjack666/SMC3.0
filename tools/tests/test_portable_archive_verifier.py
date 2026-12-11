import csv
import hashlib
import json
from pathlib import Path

from verify_ict3_history import PERIODS, verify_archive


PORTABLE_FIELDS = (
    "time_mt5_epoch", "time_mt5_clock", "open", "high", "low", "close",
    "tick_volume", "spread", "real_volume", "instrument_id", "source_symbol",
)


def build_portable_fixture(root: Path, *, wrong_source_symbol: bool = False) -> Path:
    symbol, source_symbol = "DE40", "GER40"
    epoch = 1767225600  # 2026-01-01T00:00:00Z
    clock = "2026-01-01T00:00:00"
    coverage = []
    for timeframe, period in PERIODS.items():
        path = root / "2026" / "01" / "MT5" / f"{symbol}_{timeframe}.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        row = {
            "time_mt5_epoch": epoch,
            "time_mt5_clock": clock,
            "open": "100.0", "high": "101.0", "low": "99.0", "close": "100.5",
            "tick_volume": 1, "spread": 1, "real_volume": 0,
            "instrument_id": symbol,
            "source_symbol": "DE40" if wrong_source_symbol else source_symbol,
        }
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=PORTABLE_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerow(row)
        raw = path.read_bytes()
        entry = {
            "source": "MT5", "symbol": symbol, "instrument_id": symbol,
            "source_symbol": source_symbol, "timeframe": timeframe,
            "path": path.relative_to(root).as_posix(),
            "rows": 1, "sha256": hashlib.sha256(raw).hexdigest(),
            "first_timestamp": clock, "last_timestamp": clock,
            "gaps_over_one_bar": 0, "largest_gap_seconds": 0,
            "duplicates": 0, "invalid_ohlc_rows": 0,
        }
        coverage.append(entry)
        coverage.append({
            "source": "MT5", "symbol": symbol, "instrument_id": symbol,
            "source_symbol": source_symbol, "timeframe": timeframe,
            "partition": "TOTAL", "rows": 1,
            "first_timestamp": clock, "last_timestamp": clock,
            "gaps_over_one_bar": 0, "largest_gap_seconds": 0,
            "duplicates": 0, "invalid_ohlc_rows": 0,
        })

    manifest = {
        "schema": "ict3-market-history-archive/1.0",
        "status": "PARTIAL", "download_status": "COMPLETE",
        "data_quality_status": "REVIEW_REQUIRED",
        "created_at_utc": "2026-01-05T00:00:00Z",
        "range_utc": {"from_inclusive": "2026-01-01T00:00:00Z",
                      "to_exclusive": "2026-01-05T00:00:00Z"},
        "timeframes": list(PERIODS), "coverage": coverage,
        "universe": {"catalog_symbols": 1, "mt5_symbols": 1,
                     "dukascopy_only_symbols": {}},
        "sources": {"MT5": {"server": "MetaQuotes-Demo", "account_mode": "DEMO",
                             "symbol_bindings": {symbol: source_symbol}}},
    }
    (root / "manifest.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return root


def test_verifier_accepts_portable_mt5_identity_columns(tmp_path):
    report = verify_archive(build_portable_fixture(tmp_path))
    assert report["integrity"] == "PASS"
    assert report["verified_files"] == 4
    assert report["verified_rows"] == 4
    assert report["nominal_bars_open_at_range_cutoff"] == []


def test_verifier_rejects_provider_symbol_that_disagrees_with_registry_binding(tmp_path):
    report = verify_archive(build_portable_fixture(tmp_path, wrong_source_symbol=True))
    assert report["integrity"] == "FAIL"
    assert any("source_symbol differs from reviewed provider binding" in issue
               for issue in report["issues"])
