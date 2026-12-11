from datetime import datetime as RealDatetime

import server_lifecycle
import tools.run_ict3_supervisor as entrypoint


def test_real_weekly_cycle_entry_maps_monday_trigger_to_start(tmp_path, monkeypatch):
    calls = []

    class Monday:
        @classmethod
        def now(cls, tz=None):
            return RealDatetime(2026, 12, 14, 0, 0, tzinfo=tz)

    def fake_main(args, startup_diagnostic=None):
        calls.append(args)
        return 0

    monkeypatch.setattr(entrypoint, "datetime", Monday)
    monkeypatch.setattr(entrypoint, "PRIMARY_LOG", tmp_path / "primary.log")
    monkeypatch.setattr(entrypoint, "FALLBACK_LOG", tmp_path / "fallback.log")
    monkeypatch.setattr(server_lifecycle, "main", fake_main)

    assert entrypoint.run(["weekly-cycle"]) == 0
    assert calls == [["start"]]
