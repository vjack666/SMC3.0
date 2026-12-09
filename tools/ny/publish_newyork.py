"""New York compatibility facade over the canonical two-session publisher."""
from __future__ import annotations

from datetime import date
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
LONDON_TOOLS = HERE.parent / "london"
if str(LONDON_TOOLS) not in sys.path:
    sys.path.insert(0, str(LONDON_TOOLS))

import publish_london as publisher  # noqa: E402
from session_schedule import SESSIONS  # noqa: E402

BASE = "reports/ict3_newyork"
LATEST = SESSIONS["newyork_0815"].latest_path


def _folder(session_date):
    day = _session_day(session_date)
    return f"{BASE}/snapshots/{day.isoformat()}/newyork_0815"


def _session_day(session_date):
    return session_date if isinstance(session_date, date) else date.fromisoformat(str(session_date))


def write_json(path, value):
    """Atomically write a local compatibility pointer; publishing stays shared."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    pending = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".ict3-latest-", delete=False) as output:
            pending = Path(output.name)
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
        os.replace(pending, target)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def publish(repo, session_date):
    """Promote a prebuilt canonical New York package through the shared gate."""
    window = SESSIONS["newyork_0815"]
    return publisher.promote(Path(repo).resolve(), window, _session_day(session_date))


def verified_remote_publication(repo, session_date, *, allow_newer=False):
    """Return evidence only for a fully certified current-session pointer."""
    del allow_newer  # The shared reader intentionally verifies only the requested date.
    result = publisher.certify_latest(
        SESSIONS["newyork_0815"], _session_day(session_date))
    if result.get("advance_gpt") is not True or result.get("status") != "CANONICAL_CERTIFIED":
        return None
    latest = result["latest"]
    return {
        "status": "PUBLISHED",
        "session_date": latest["session_date"],
        "snapshot_id": latest["snapshot_id"],
        "snapshot_commit": latest["verified_commit"],
        "latest_commit": result["main_sha"],
        "latest_path": LATEST,
        "files_verified": latest["files_verified"],
        "manifest_sha256": latest["manifest_sha256"],
        "verified_remote": True,
    }
