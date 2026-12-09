from datetime import datetime, timezone

from tools.london.archive_two_years import chunk_and_write


def test_total_largest_gap_counts_regular_bar_intervals(tmp_path):
    start = int(datetime(2025, 1, 1, tzinfo=timezone.utc).timestamp())
    rows = [
        {"time_epoch": start + offset, "open": 10.0, "high": 11.0,
         "low": 9.0, "close": 10.5}
        for offset in (0, 86400, 172800)
    ]

    parts, totals = chunk_and_write(
        tmp_path, "Dukascopy", "UKOUSD", "D1", rows,
        ("time_epoch", "open", "high", "low", "close"), 86400)

    assert totals["gaps_over_one_bar"] == 0
    assert totals["largest_gap_seconds"] == 86400
    assert len(parts) == 1
    assert parts[0]["largest_gap_seconds"] == 86400
