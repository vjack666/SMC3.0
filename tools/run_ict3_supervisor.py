"""Stable Scheduled Task entry point for the per-user ICT 3.0 supervisor.

This entry point supplies the supervisor operation by default. The weekly
Windows task uses the same silent entry point for policy reconciliation.
"""

from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from io import StringIO
import json
import os
from pathlib import Path
import sys
import traceback
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PRIMARY_LOG = ROOT / "runtime" / "ict3-server-lifecycle" / "supervisor-entry.log"
FALLBACK_LOG = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "ICT3" / "logs" / "supervisor-entry.log"


def _record(event: str, **details: Any) -> None:
    row = {"at_utc": datetime.now(timezone.utc).isoformat(), "event": event, **details}
    encoded = json.dumps(row, ensure_ascii=False) + "\n"
    errors = []
    for destination in (PRIMARY_LOG, FALLBACK_LOG):
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("a", encoding="utf-8") as stream:
                stream.write(encoded)
                stream.flush()
            return
        except OSError as exc:
            errors.append(f"{destination}: {type(exc).__name__}: {exc}")
    # The supervisor log may itself be inaccessible. Avoid printing secrets or
    # command-line contents; keep only the two file-write failures.
    try:
        sys.stderr.write("ICT3 supervisor entry logging failed: " + "; ".join(errors) + "\n")
    except Exception:
        pass


def _record_boot_failure(event: str, **details: Any) -> None:
    # This log contains only startup diagnostics, never the IPC key or account data.
    row = {"at_utc": datetime.now(timezone.utc).isoformat(), "event": event, **details}
    try:
        FALLBACK_LOG.parent.mkdir(parents=True, exist_ok=True)
        with FALLBACK_LOG.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass


def run(argv: list[str] | None = None) -> int:
    arguments = argv or []
    if arguments not in ([], ["reconcile-weekend"], ["weekly-cycle"]):
        _record("entry_invalid_operation")
        return 2
    operation = arguments[0] if arguments else "supervisor"
    sys.path.insert(0, str(ROOT))
    try:
        if operation == "weekly-cycle":
            from ict3_weekend import ECUADOR

            operation = "start" if datetime.now(ECUADOR).weekday() == 0 else "reconcile-weekend"
        _record("entry_started", pid=os.getpid(), executable=sys.executable,
                repository=str(ROOT), operation=operation)
        from server_lifecycle import main

        if operation == "supervisor":
            exit_code = int(main([operation], startup_diagnostic=_record_boot_failure))
            _record("entry_returned", operation=operation, exit_code=exit_code)
            return exit_code

        diagnostics = StringIO()
        with redirect_stdout(diagnostics), redirect_stderr(diagnostics):
            exit_code = int(main([operation], startup_diagnostic=_record_boot_failure))
        try:
            result = json.loads(diagnostics.getvalue())
        except json.JSONDecodeError:
            result = {}
        fields = {key: result[key] for key in
                  ("ok", "error", "state", "weekly_state", "last_shutdown_reason")
                  if isinstance(result, dict) and key in result}
        _record("entry_returned", operation=operation, exit_code=exit_code, **fields)
        if exit_code:
            try:
                from sesiones import notify_windows

                detail = fields.get("error") or "Consulta el registro del supervisor."
                notify_windows("ICT 3.0 · Ciclo semanal", str(detail)[:240])
            except Exception as exc:
                _record("entry_notice_failed", error_type=type(exc).__name__)
        return exit_code
    except BaseException as exc:
        _record("entry_failed", error_type=type(exc).__name__, error=str(exc),
                traceback=traceback.format_exc())
        if isinstance(exc, KeyboardInterrupt):
            return 130
        return 1


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1:]))
