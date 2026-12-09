"""Compatibility entry point for the unified ICT3 New York session pipeline."""
from __future__ import annotations

import argparse
from datetime import date, datetime, time as time_cls, timezone
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
LONDON_TOOLS = HERE.parent / "london"
if str(LONDON_TOOLS) not in sys.path:
    sys.path.insert(0, str(LONDON_TOOLS))

from session_schedule import SESSIONS, GUAYAQUIL_TZ  # noqa: E402

NY = ZoneInfo(SESSIONS["newyork_0815"].timezone)
EC = ZoneInfo(GUAYAQUIL_TZ)
UTC = timezone.utc
OPEN_LOCAL = time_cls(8, 0)
DEFAULT_ROOT = "reports/ict3_newyork"


def resolve_session(date_str: str, minute: int = 15) -> dict:
    day = date.fromisoformat(date_str)
    opened = datetime.combine(day, OPEN_LOCAL, NY)
    window = SESSIONS["newyork_0815"]
    cutoff = datetime.combine(day, time_cls(8, minute), NY)
    return {
        "session_date": day.isoformat(),
        "open_new_york": opened.isoformat(),
        "open_guayaquil": opened.astimezone(EC).isoformat(),
        "open_utc": opened.astimezone(UTC).isoformat(),
        "open_utc_epoch": int(opened.timestamp()),
        "cutoff_new_york": cutoff.isoformat(),
        "cutoff_guayaquil": cutoff.astimezone(EC).isoformat(),
        "cutoff_utc": cutoff.astimezone(UTC).isoformat(),
        "cutoff_utc_epoch": int(cutoff.timestamp()),
        "ny_tzname": cutoff.tzname(),
        "cutoff_from_schedule": cutoff == window.cutoff(day),
    }


def mt5_clock(epoch: int | None, offset: int) -> str | None:
    if epoch is None:
        return None
    return datetime.fromtimestamp(int(epoch) + int(offset), UTC).isoformat().replace("+00:00", "Z")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=str(REPO))
    parser.add_argument("--no-publish", action="store_true",
                        help="generar y validar localmente sin publicar")
    args = parser.parse_args(argv)
    # Import after path setup; this delegates capture and export to the shared runner.
    import run_daily as shared

    try:
        window = SESSIONS["newyork_0815"]
        now = datetime.now(UTC)
        result = shared.run_session(
            Path(args.repo).resolve(), window, requested_day=window.market_date(now),
            no_publish=args.no_publish, now_override=now,
        )
    except Exception as exc:
        print(json.dumps({"status": "CANONICAL_BLOCKED", "advance_gpt": False,
                          "error": type(exc).__name__}, ensure_ascii=False), flush=True)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    return 0 if (result.get("advance_gpt") is True or result.get("ok") is True
                 or (result.get("status") == "CANONICAL_PARTIAL"
                     and result.get("technical_status") == "PASS")) else 2


if __name__ == "__main__":
    raise SystemExit(main())
