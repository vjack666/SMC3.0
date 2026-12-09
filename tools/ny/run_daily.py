"""Compatibility entry point routed through the shared session publisher."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
LONDON_TOOLS = HERE.parent / "london"
if str(LONDON_TOOLS) not in sys.path:
    sys.path.insert(0, str(LONDON_TOOLS))

import freshness as fr  # noqa: E402
import run_daily as shared  # noqa: E402
from session_schedule import SESSIONS  # noqa: E402

WINDOW = SESSIONS["newyork_0815"]


def run_current_session(repo=REPO, *, no_publish=False, scheduled=False,
                        now_epoch=None, session_date=None) -> dict:
    """Use the same capture, validation, manifest, promotion and read gate as London."""
    now_epoch = int(time.time()) if now_epoch is None else int(now_epoch)
    now = datetime.fromtimestamp(now_epoch, timezone.utc)
    market_day = WINDOW.market_date(now)
    requested_day = date.fromisoformat(session_date) if session_date else market_day
    if requested_day != market_day:
        raise ValueError("la fecha de sesión debe corresponder al reloj de Nueva York")
    if scheduled and not WINDOW.is_due("capture", now):
        raise ValueError("fuera de la ventana de captura de Nueva York")
    return shared.run_session(
        Path(repo).resolve(), WINDOW, requested_day=requested_day,
        no_publish=no_publish, now_override=now,
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=str(REPO))
    parser.add_argument("--no-publish", action="store_true",
                        help="generar y validar localmente sin publicar")
    parser.add_argument("--scheduled", action="store_true",
                        help="exigir la ventana de captura de Nueva York")
    args = parser.parse_args(argv)
    try:
        result = run_current_session(args.repo, no_publish=args.no_publish,
                                     scheduled=args.scheduled)
    except Exception as exc:
        raise SystemExit(fr.sanitize_reason(exc)) from exc
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    return 0 if (result.get("advance_gpt") is True or result.get("ok") is True
                 or (result.get("status") == "CANONICAL_PARTIAL"
                     and result.get("technical_status") == "PASS")) else 2


if __name__ == "__main__":
    raise SystemExit(main())
