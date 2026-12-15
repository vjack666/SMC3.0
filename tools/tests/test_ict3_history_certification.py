from datetime import datetime, timezone
import hashlib
import socket
import sys
from types import SimpleNamespace
import urllib.request

from tools.ict3_history_certification import (
    ACCEPTED,
    REJECTED,
    REVIEW_REQUIRED,
    OffsetWindow,
    VersionedCalendar,
    VersionedOffsetMap,
    broker_wall_to_utc,
    build_replay_windows,
    build_interval_ledger,
    classify_interval,
    replay_restored_fixture,
    restore_local_fixture,
    validate_source_claim,
)
from tools.tests.test_verify_ict3_history import _build_archive
from tools.verify_ict3_history import verify_archive


def epoch(value):
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())


def classify(**overrides):
    args = {
        "provider": "Dukascopy", "symbol": "UKOUSD", "contract": "brentcmdusd",
        "timeframe": "M15", "previous_open": 1000, "current_open": 1900,
        "calendar": None, "trusted_baseline": True, "source_identity_verified": True,
        "bar_closed_at_cutoff": True,
    }
    args.update(overrides)
    return classify_interval(**args)


def test_versioned_calendar_documents_weekend_and_holiday_closures():
    cases = [
        ("weekend", "2026-01-02T20:45:00Z", "2026-01-05T00:00:00Z"),
        ("holiday", "2026-01-05T23:45:00Z", "2026-01-06T12:00:00Z"),
    ]
    for label, previous, current in cases:
        start, end = epoch(previous), epoch(current)
        calendar = VersionedCalendar(
            "Dukascopy", "UKOUSD", "brentcmdusd", "M15", "fixture-calendar-v1",
            start, end + 900, (), ((start + 900, end, label),),
        )
        result = classify(previous_open=start, current_open=end, calendar=calendar)
        assert result["status"] == ACCEPTED
        assert result["missing_open_count"] == 0
        assert result["calendar_version"] == "fixture-calendar-v1"


def test_missing_m15_open_bar_is_reviewed_without_inserting_a_row():
    previous = epoch("2026-01-07T09:00:00Z")
    current = previous + 1800
    original = [previous, current]
    calendar = VersionedCalendar(
        "Dukascopy", "UKOUSD", "brentcmdusd", "M15", "fixture-calendar-v2",
        previous, current + 900, (previous + 900,), (),
    )
    result = classify(previous_open=previous, current_open=current, calendar=calendar)
    assert result["status"] == REVIEW_REQUIRED
    assert result["missing_open_count"] == 1
    assert original == [previous, current]


def test_fifty_day_index_outage_stays_review_and_segments_quarantine_independently():
    days = 86400
    opens = [0, days, 2 * days, 52 * days, 53 * days, 54 * days]
    gap = classify(provider="MT5", symbol="US500", contract="US500.cash", timeframe="D1",
                    previous_open=opens[2], current_open=opens[3], calendar=None,
                    historical_offset_proven=False)
    assert (opens[3] - opens[2]) // days == 50
    assert gap["status"] == REVIEW_REQUIRED
    states = [ACCEPTED, ACCEPTED, gap["status"], ACCEPTED, ACCEPTED]
    replay = build_replay_windows(opens, states, warmup_bars=1)
    assert len(replay["windows"]) == 2
    assert replay["windows"][0]["bar_indices"] == [1]
    assert replay["windows"][1]["bar_indices"] == [4, 5]
    assert replay["quarantined_bar_indices"] == [0, 2, 3]
    assert replay["denominator_bar_indices"] == [1, 4, 5]
    assert 2 not in replay["denominator_bar_indices"]
    assert 3 not in replay["denominator_bar_indices"]


def test_dst_without_dated_map_is_review_and_versioned_conversion_is_repeatable():
    wall = "2026-03-29T03:30:00"
    assert broker_wall_to_utc(wall, None)["status"] == REVIEW_REQUIRED
    start = epoch("2026-03-29T02:00:00Z")
    end = epoch("2026-03-29T04:00:00Z")
    mapping = VersionedOffsetMap("fixture-broker", "fixture-offset-v1",
                                 (OffsetWindow(start, end, 3600),))
    first = broker_wall_to_utc(wall, mapping)
    second = broker_wall_to_utc(wall, mapping)
    assert first == second
    assert first["status"] == ACCEPTED
    assert first["utc"] == "2026-03-29T02:30:00Z"


def test_both_dst_overlap_folds_remain_ambiguous_and_fail_closed():
    wall_epoch = epoch("2026-10-25T02:30:00Z")
    first_fold_utc = wall_epoch - 7200
    second_fold_utc = wall_epoch - 3600
    ambiguous = VersionedOffsetMap("fixture", "dst-overlap-v2", (
        OffsetWindow(epoch("2026-10-25T00:00:00Z"), epoch("2026-10-25T01:00:00Z"), 7200),
        OffsetWindow(epoch("2026-10-25T01:00:00Z"), epoch("2026-10-25T02:00:00Z"), 3600),
    ))
    candidates = ambiguous.utc_candidates(wall_epoch)
    assert candidates == [(first_fold_utc, 7200), (second_fold_utc, 3600)]
    result = broker_wall_to_utc("2026-10-25T02:30:00", ambiguous)
    assert result["status"] == REVIEW_REQUIRED
    assert result["utc"] is None


def test_nonexistent_dst_gap_wall_time_remains_review_required():
    gap = VersionedOffsetMap("fixture", "dst-gap-v2", (
        OffsetWindow(epoch("2026-03-29T00:00:00Z"), epoch("2026-03-29T01:00:00Z"), 3600),
        OffsetWindow(epoch("2026-03-29T01:00:00Z"), epoch("2026-03-29T02:00:00Z"), 0),
    ))
    result = broker_wall_to_utc("2026-03-29T02:30:00", gap)
    assert result["status"] == REVIEW_REQUIRED
    assert result["utc"] is None


def test_verified_utc_interval_remains_accepted_across_dst_change():
    previous = epoch("2026-03-29T01:45:00Z")
    current = epoch("2026-03-29T02:00:00Z")
    calendar = VersionedCalendar(
        "Dukascopy", "UKOUSD", "brentcmdusd", "M15", "utc-dst-fixture-v1",
        previous, current + 900, (), (),
    )
    result = classify(previous_open=previous, current_open=current, calendar=calendar)
    assert result["status"] == ACCEPTED


def test_archive_verifier_emits_fail_closed_provider_separated_b4_ledger(tmp_path):
    mt5 = _build_archive(tmp_path / "mt5", "MT5")
    report = verify_archive(mt5)
    ledger = report["interval_ledger"]
    assert ledger["status"] == REVIEW_REQUIRED
    assert ledger["denominator"] == 0
    assert ledger["accepted_intervals"] == 0
    assert all(row["status"] == REVIEW_REQUIRED for row in ledger["series"])
    assert all(row["calendar_ref"] is None and row["calendar_sha256"] is None
               for row in ledger["series"])
    assert report["b4_accepted_intervals"] == 0
    assert report["b4_denominator"] == 0


def test_interval_ledger_keeps_provider_series_separate_and_requires_calendar_hash():
    start = epoch("2026-01-01T00:00:00Z")
    calendar = VersionedCalendar("Dukascopy", "UKOUSD", "brent", "M15", "cal-v1",
                                  start, start + 3600, (), ((start + 900, start + 1800, "closure"),),
                                  "a" * 64)
    evidence = {("Dukascopy", "UKOUSD", "M15"): {
        "calendar": calendar, "collector_hash_verified": True,
        "source_identity_verified": True, "trusted_baseline": True,
        "bar_closed_at_cutoff": True, "contract": "brent", "warmup_bars": 0,
    }}
    rows = [
        {"source": "Dukascopy", "symbol": "UKOUSD", "timeframe": "M15",
         "epochs": [start, start + 1800, start + 2700]},
        {"source": "MT5", "symbol": "UKOUSD", "timeframe": "M15",
         "epochs": [start, start + 900, start + 1800]},
    ]
    report = build_interval_ledger(rows, evidence)
    assert len(report["series"]) == 2
    assert report["series"][0]["source"] == "Dukascopy"
    assert report["series"][0]["status"] == ACCEPTED
    assert report["series"][1]["status"] == REVIEW_REQUIRED
    assert report["series"][1]["denominator"] == 0


def test_provider_and_contract_substitution_is_rejected_and_dukas_scope_is_limited():
    substituted = validate_source_claim(
        observed_provider="Dukascopy", declared_provider="MT5",
        observed_symbol="UKOUSD", declared_symbol="UKOUSD",
        observed_contract="brentcmdusd", declared_contract="UKOUSD.cash",
    )
    unapproved_dukas_symbol = validate_source_claim(
        observed_provider="Dukascopy", declared_provider="Dukascopy",
        observed_symbol="EURUSD", declared_symbol="EURUSD",
        observed_contract="EURUSD", declared_contract="EURUSD",
    )
    approved = validate_source_claim(
        observed_provider="Dukascopy", declared_provider="Dukascopy",
        observed_symbol="USOUSD", declared_symbol="USOUSD",
        observed_contract="lightcmdusd", declared_contract="lightcmdusd",
    )
    assert substituted["status"] == REJECTED
    assert unapproved_dukas_symbol["status"] == REJECTED
    assert approved["status"] == ACCEPTED


def test_open_candle_and_missing_trusted_baseline_cannot_be_accepted():
    assert classify(bar_closed_at_cutoff=False)["status"] == REJECTED
    assert classify(trusted_baseline=False)["status"] == REVIEW_REQUIRED


def test_offline_restore_is_deterministic_does_not_call_network_or_mt5_and_preserves_source(
        tmp_path, monkeypatch):
    source = tmp_path / "fixture"
    source.mkdir()
    raw = source / "2026" / "01" / "Dukascopy" / "UKOUSD_M15.csv"
    raw.parent.mkdir(parents=True)
    raw.write_text(
        "time_epoch,open,high,low,close,closed\n"
        "1767225600,75.0,76.0,74.5,75.5,true\n"
        "1767226500,75.5,76.2,75.1,76.0,true\n",
        encoding="utf-8", newline="")
    manifest = source / "manifest.json"
    manifest.write_bytes(b'{"provider":"Dukascopy","symbol":"UKOUSD"}')
    before = {p.relative_to(source).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in source.rglob("*") if p.is_file()}
    calls = []

    def forbidden(*_args, **_kwargs):
        calls.append("external-call")
        raise AssertionError("offline restore attempted network or terminal access")

    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(urllib.request, "urlretrieve", forbidden)
    monkeypatch.setitem(sys.modules, "MetaTrader5", SimpleNamespace(
        initialize=forbidden, copy_rates_range=forbidden, copy_rates_from=forbidden))
    paths = ["manifest.json", "2026/01/Dukascopy/UKOUSD_M15.csv"]
    first = restore_local_fixture(source, tmp_path / "restore-a", paths)
    second = restore_local_fixture(source, tmp_path / "restore-b", paths)
    replay_a = replay_restored_fixture(tmp_path / "restore-a",
                                       "2026/01/Dukascopy/UKOUSD_M15.csv")
    replay_b = replay_restored_fixture(tmp_path / "restore-b",
                                       "2026/01/Dukascopy/UKOUSD_M15.csv")
    assert first == second
    assert replay_a == replay_b
    assert replay_a["rows"] == 2
    assert replay_a["mode"] == "offline-fixture-only"
    assert calls == []
    assert (tmp_path / "restore-a" / "inventory.json").read_bytes() == (
        tmp_path / "restore-b" / "inventory.json").read_bytes()
    assert (tmp_path / "restore-a" / "replay-output.json").read_bytes() == (
        tmp_path / "restore-b" / "replay-output.json").read_bytes()
    after = {p.relative_to(source).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in source.rglob("*") if p.is_file()}
    assert before == after


def test_archive_verification_is_idempotent_and_source_bytes_remain_unchanged(tmp_path):
    archive = _build_archive(tmp_path / "archive")
    before = {p.relative_to(archive).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in archive.rglob("*") if p.is_file()}
    first = verify_archive(archive)
    second = verify_archive(archive)
    after = {p.relative_to(archive).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in archive.rglob("*") if p.is_file()}
    assert first == second
    assert before == after
