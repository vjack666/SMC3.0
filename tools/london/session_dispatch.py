"""Run a due ICT3 capture or certify its remote package for GPT reading."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from session_schedule import GUAYAQUIL_TZ, PHASES, SESSIONS, describe_phase

HERE = Path(__file__).resolve().parent


def capture(window, repo):
    command = [
        sys.executable, str(HERE / "run_daily.py"),
        "--repo", str(repo), "--engine-root", str(HERE.parents[1]),
        "--session", window.name,
    ]
    result = subprocess.run(
        command, cwd=repo, text=True, encoding="utf-8", errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8",
             "ICT3_ACCOUNT_CONFIG": os.environ.get(
                 "ICT3_ACCOUNT_CONFIG", str(Path(repo) / "data" / "cuenta.json"))},
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    return {
        "status": "CAPTURE_FINISHED" if result.returncode == 0 else "CAPTURE_FAILED",
        "exit_code": result.returncode,
        "output": result.stdout,
    }


def read(window, market_date):
    from publish_london import certify_latest

    return certify_latest(window, market_date)


def dispatch(window, phase, repo, now, *, capture_action=capture, read_action=read):
    day = window.market_date(now)
    report = {
        "session": window.name,
        "session_date": day.isoformat(),
        "phase": phase,
        "checked_at_utc": now.astimezone(timezone.utc).isoformat(),
        "checked_at_guayaquil": now.astimezone(ZoneInfo(GUAYAQUIL_TZ)).isoformat(),
        "scheduled_for": describe_phase(window, phase, day),
        "status": "NOT_SCHEDULED",
        "advance_gpt": False,
        "entry_authorized": False,
    }
    if not window.is_due(phase, now):
        return 0, report

    if phase == "capture":
        result = capture_action(window, repo)
        report.update(result)
        return result["exit_code"], report

    result = read_action(window, day)
    proof_fields = ("latest", "main_sha", "raw_manifest", "raw_readme")
    advance_gpt = (
        result.get("status") == "CANONICAL_CERTIFIED"
        and result.get("advance_gpt") is True
        and not result.get("errors")
        and all(result.get(field) for field in proof_fields)
    )
    if advance_gpt:
        report.update(status=result["status"], advance_gpt=True, errors=[])
        report.update({field: result[field] for field in proof_fields})
    else:
        report.update(status="CANONICAL_BLOCKED",
                      errors=result.get("errors") or ["Certificación remota incompleta"])
    return (0 if advance_gpt else 2), report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=HERE.parents[1])
    parser.add_argument("--account-config", type=Path,
                        help="archivo de cuenta externo al checkout de código")
    parser.add_argument("--archive-root", type=Path,
                        help="archivo histórico Dukascopy externo al checkout de código")
    parser.add_argument("--session", choices=SESSIONS, required=True)
    parser.add_argument("--phase", choices=PHASES, required=True)
    parser.add_argument("--log", type=Path, help="Append evidence for the due run to this JSONL file.")
    args = parser.parse_args(argv)
    if args.account_config:
        os.environ["ICT3_ACCOUNT_CONFIG"] = str(args.account_config.expanduser().resolve())
    if args.archive_root:
        os.environ["ICT3_DUKASCOPY_ARCHIVE"] = str(args.archive_root.expanduser().resolve())
    now = datetime.now(timezone.utc)
    window = SESSIONS[args.session]
    try:
        code, report = dispatch(window, args.phase, args.repo.resolve(), now)
    except Exception as exc:
        # A dependency/network failure must never produce a GPT-ready result.
        code = 2
        report = {
            "session": args.session,
            "phase": args.phase,
            "status": "DISPATCH_FAILED",
            "error_type": type(exc).__name__,
            "checked_at_utc": now.isoformat(),
            "advance_gpt": False,
            "entry_authorized": False,
        }
    line = json.dumps(report, ensure_ascii=True)
    if args.log and report["status"] != "NOT_SCHEDULED":
        args.log.parent.mkdir(parents=True, exist_ok=True)
        with args.log.open("a", encoding="utf-8") as output:
            output.write(line + "\n")
    print(line)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
