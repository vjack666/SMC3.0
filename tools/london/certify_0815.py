"""Independent 08:40 London certification of the canonical 08:15 snapshot.

This reads GitHub main at an immutable commit, then verifies the referenced
snapshot at its immutable publication commit. It never regenerates or republishes
a snapshot and never authorizes orders.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from pathlib import PurePosixPath
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import london_window as london  # noqa: E402
import publish_london as publisher  # noqa: E402

BASE = "reports/ict3_london"
TASK_NAME = "ICT3_Londres_0840_CERT"
SHA_RE = re.compile(r"[0-9a-f]{40}\Z")


def utc_now():
    return datetime.now(timezone.utc)


def parse_instant(value):
    if not isinstance(value, str):
        raise ValueError("timestamp ausente")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp sin zona horaria")
    return parsed.astimezone(timezone.utc)


def remote_main_sha():
    rows = publisher.run([
        "git", "ls-remote", "--exit-code",
        f"https://github.com/{publisher.REPO_SLUG}.git", "refs/heads/main",
    ]).split()
    if len(rows) != 2 or rows[1] != "refs/heads/main" or not SHA_RE.fullmatch(rows[0]):
        raise RuntimeError("no se pudo obtener un SHA remoto valido para main")
    return rows[0]


def _json_remote(path, sha):
    value = json.loads(publisher.remote_bytes(path, sha))
    if not isinstance(value, dict):
        raise ValueError(f"JSON remoto no es un objeto: {path}")
    return value


def verify_remote_bundle(folder, sha):
    """Verify a published bundle without relying on a local snapshot copy."""
    manifest_path = folder + "/manifest.json"
    manifest_raw = publisher.remote_bytes(manifest_path, sha)
    manifest = json.loads(manifest_raw)
    if not isinstance(manifest, dict):
        raise ValueError("manifest remoto no es un objeto JSON")
    entries = manifest.get("files")
    if (not isinstance(entries, list) or not entries
            or len(entries) != manifest.get("file_count")):
        raise ValueError("manifest remoto incompleto")
    seen = set()
    normalized = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("entrada invalida en manifest remoto")
        rel = entry.get("path")
        if (not isinstance(rel, str) or not rel or PurePosixPath(rel).as_posix() != rel
                or rel.startswith("/") or any(part in {"", ".", "..", ".git"}
                                                for part in rel.split("/"))
                or rel in seen or type(entry.get("bytes")) is not int or entry["bytes"] < 0
                or not isinstance(entry.get("sha256"), str)
                or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])):
            raise ValueError("ruta/hash/bytes invalido en manifest remoto")
        seen.add(rel)
        normalized.append(entry)
    if "validation.json" not in seen:
        raise ValueError("manifest remoto no incluye validation.json")

    def verify_entry(entry):
        path = folder + "/" + entry["path"]
        data = publisher.remote_bytes(path, sha)
        data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        if (len(data) != entry["bytes"]
                or hashlib.sha256(data).hexdigest() != entry["sha256"]
                or (entry["path"] == "snapshot_global.md" and b"ICT" not in data)):
            return path
        return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        errors = [item for item in pool.map(verify_entry, normalized) if item]
    return {"ok": not errors, "sha": sha, "files_checked": len(normalized),
            "errors": errors, "manifest": manifest,
            "raw_manifest": f"https://raw.githubusercontent.com/{publisher.REPO_SLUG}/{sha}/{manifest_path}"}


def _closed_m15_proof(manifest, cutoff):
    exported = manifest.get("symbols_exported")
    requested = manifest.get("symbols_requested")
    unavailable = manifest.get("symbols_unavailable")
    if not all(isinstance(x, list) for x in (exported, requested, unavailable)):
        return False, {"reason": "coverage_lists_missing"}
    if (len(exported) != len(set(exported)) or len(requested) != len(set(requested))
            or len(unavailable) != len(set(unavailable))):
        return False, {"reason": "duplicate_symbol_records"}
    missing = sorted(set(requested) - set(exported) - set(unavailable))
    overlap = sorted(set(exported) & set(unavailable))
    if missing or overlap:
        return False, {"reason": "coverage_not_accounted_for", "missing": missing,
                       "overlap": overlap}
    broker_offset = manifest.get("broker_clock_offset_seconds")
    engine_cutoff = manifest.get("freshness", {}).get("engine_cutoff")
    coverage = manifest.get("coverage", {}).get("coverage_by_symbol_tf", {})
    freshness = manifest.get("freshness", {}).get("freshness_by_symbol_tf", {})
    if type(broker_offset) is not int or type(engine_cutoff) is not int:
        return False, {"reason": "broker_or_engine_cutoff_missing"}
    if engine_cutoff != cutoff + broker_offset:
        return False, {"reason": "engine_cutoff_mismatch"}
    bad = []
    for symbol in exported:
        candle = coverage.get(symbol, {}).get("M15", {})
        fresh = freshness.get(symbol, {}).get("M15", {})
        if (candle.get("present") is not True or candle.get("last_closed") != engine_cutoff
                or fresh.get("last_closed") != engine_cutoff
                or fresh.get("freshness_status") != "FRESH"):
            bad.append(symbol)
    return not bad, {"requested": len(requested), "exported": len(exported),
                     "explicitly_unavailable": len(unavailable),
                     "closed_m15_verified": len(exported) - len(bad), "bad_symbols": bad}


def scheduled_task_evidence(now_london):
    """Read Task Scheduler's own LastRunTime; a CLI flag cannot certify this."""
    if os.name != "nt":
        return {"ok": False, "reason": "not_windows"}
    powershell = os.environ.get("ICT3_POWERSHELL_EXE") or "powershell.exe"
    script = (
        "$t=Get-ScheduledTask -TaskName '" + TASK_NAME + "' -ErrorAction Stop; "
        "$i=Get-ScheduledTaskInfo -InputObject $t; "
        "[pscustomobject]@{TaskName=$t.TaskName;LastRunTime=$i.LastRunTime.ToString('o')} "
        "| ConvertTo-Json -Compress"
    )
    try:
        proc = subprocess.run([powershell, "-NoProfile", "-NonInteractive", "-Command", script],
                              capture_output=True, text=True, timeout=10, check=False)
        if proc.returncode != 0:
            return {"ok": False, "reason": "task_query_failed"}
        data = json.loads(proc.stdout)
        last_run = parse_instant(data.get("LastRunTime"))
        last_london = last_run.astimezone(london._zone("Europe/London"))
        same_session = last_london.date() == now_london.date()
        in_scheduled_window = (last_london.hour == 8 and 40 <= last_london.minute < 55)
        ok = data.get("TaskName") == TASK_NAME and same_session and in_scheduled_window
        return {"ok": ok, "task_name": data.get("TaskName"),
                "last_run_london": last_london.isoformat(),
                "reason": None if ok else "last_run_not_today_at_0840"}
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, json.JSONDecodeError):
        return {"ok": False, "reason": "task_query_unavailable"}


def certify(repo_root, session_date, *, now=None, scheduler_evidence=None):
    """Verify remote latest and the referenced snapshot; do not infer live success."""
    checked_at = (now or utc_now()).astimezone(timezone.utc)
    now_london = checked_at.astimezone(london._zone("Europe/London"))
    deadline = london.resolve_cutoff(session_date, minute=40)
    cutoff = london.resolve_cutoff(session_date, minute=15)
    result = {
        "schema_version": "ict3-london-0815-certification/1.0",
        "mode": "SCHEDULED_0840_INDEPENDENT_REMOTE_CHECK",
        "entry_authorized": False,
        "engine_mode": "OBSERVE_ONLY_NO_ORDER",
        "session_date": session_date,
        "checked_at_utc": checked_at.isoformat().replace("+00:00", "Z"),
        "technical_cutoff_london": cutoff["cutoff_london_iso"],
        "consumer_deadline_london": deadline["cutoff_london_iso"],
        "scheduled_task_name": TASK_NAME,
        "scheduled_task_evidence": None,
        "scheduled_task_seen": False,
        "checks": {},
        "failures": [],
    }

    def check(name, ok, detail=None):
        result["checks"][name] = {"status": "PASS" if ok else "FAIL", "detail": detail}
        if not ok:
            result["failures"].append(name)
        return ok

    in_window = (now_london.date().isoformat() == session_date
                 and now_london.hour == 8 and now_london.minute >= 40
                 and now_london.minute < 55)
    if not in_window:
        result["checks"]["scheduled_execution_window"] = {
            "status": "SKIPPED",
            "detail": {"actual_london": now_london.isoformat(),
                       "required": "08:40-08:54 Europe/London"},
        }
        result["production_status"] = "SKIPPED_OUTSIDE_SCHEDULE_WINDOW"
        return result

    scheduler_evidence = scheduler_evidence or scheduled_task_evidence(now_london)
    result["scheduled_task_evidence"] = scheduler_evidence
    result["scheduled_task_seen"] = scheduler_evidence.get("ok") is True
    check("scheduled_execution_window", True,
          {"actual_london": now_london.isoformat(), "required": "08:40-08:54 Europe/London"})

    main_sha = remote_main_sha()
    latest_path = BASE + "/latest.json"
    latest = _json_remote(latest_path, main_sha)
    check("remote_latest_read", True, {"main_sha": main_sha, "path": latest_path})

    expected_folder = f"{BASE}/snapshots/{session_date}/london_0815"
    pointer_ok = (
        latest.get("status") == "VALIDATED"
        and latest.get("validation_status") == "PASS"
        and latest.get("london_date") == session_date
        and latest.get("path") == expected_folder
        and latest.get("manifest") == expected_folder + "/manifest.json"
        and latest.get("snapshot_cutoff_utc") == cutoff["cutoff_utc_epoch"]
        and latest.get("snapshot_cutoff_london") == cutoff["cutoff_london_iso"]
        and latest.get("engine_mode") == "OBSERVE_ONLY_NO_ORDER"
        and latest.get("verified_commit") and SHA_RE.fullmatch(latest["verified_commit"])
    )
    check("latest_pointer_matches_session", pointer_ok,
          {"snapshot_id": latest.get("snapshot_id"), "path": latest.get("path"),
           "cutoff_utc": latest.get("snapshot_cutoff_utc"),
           "validation_status": latest.get("validation_status")})
    if not pointer_ok:
        result["production_status"] = "PENDING_SCHEDULED_VALIDATION"
        return result

    witness_sha = latest["verified_commit"]
    folder = latest["path"]
    verify = verify_remote_bundle(folder, witness_sha)
    manifest = verify["manifest"]
    validation = _json_remote(folder + "/validation.json", witness_sha)
    check("remote_manifest_and_files", verify.get("ok") is True,
          {"files_checked": verify.get("files_checked"), "errors": verify.get("errors", [])})
    check("validation_pass", (manifest.get("validation_ok") is True
                                and manifest.get("validation_status") == "PASS"
                                and validation.get("ok") is True
                                and validation.get("status") == "PASS"),
          {"manifest_status": manifest.get("validation_status"),
           "validation_status": validation.get("status")})
    source_ok = (manifest.get("provider") == "MetaTrader5"
                 and manifest.get("london_date") == session_date
                 and manifest.get("snapshot_cutoff_utc") == cutoff["cutoff_utc_epoch"]
                 and manifest.get("snapshot_cutoff_london") == cutoff["cutoff_london_iso"]
                 and manifest.get("engine_mode") == "OBSERVE_ONLY_NO_ORDER")
    check("real_source_and_cutoff", source_ok,
          {"provider": manifest.get("provider"), "snapshot_id": manifest.get("snapshot_id"),
           "cutoff_utc": manifest.get("snapshot_cutoff_utc")})
    coverage_ok, coverage_detail = _closed_m15_proof(manifest, cutoff["cutoff_utc_epoch"])
    check("closed_m15_and_symbol_coverage", coverage_ok, coverage_detail)
    check("pointer_matches_manifest", latest.get("snapshot_id") == manifest.get("snapshot_id"),
          {"pointer_snapshot_id": latest.get("snapshot_id"),
           "manifest_snapshot_id": manifest.get("snapshot_id")})

    try:
        published = parse_instant(latest.get("published_at_utc"))
        verified = parse_instant(latest.get("snapshot_remote_verified_at_utc"))
        deadline_utc = datetime.fromtimestamp(deadline["cutoff_utc_epoch"], timezone.utc)
        timing_ok = published <= verified < deadline_utc
        timing_detail = {"published_at_utc": latest.get("published_at_utc"),
                         "snapshot_remote_verified_at_utc": latest.get("snapshot_remote_verified_at_utc"),
                         "deadline_utc": deadline_utc.isoformat().replace("+00:00", "Z")}
    except (ValueError, TypeError, OverflowError):
        timing_ok, timing_detail = False, {"reason": "timestamps_missing_or_invalid"}
    check("publication_and_remote_verification_before_0840", timing_ok, timing_detail)

    # A remotely valid bundle is not production-certified until the persistent
    # 08:40 trigger itself is observed. This prevents a manual replay from
    # being represented as a scheduled production consumer run.
    all_checks_pass = not result["failures"]
    result["production_status"] = (
        "PRODUCTION_VERIFIED" if all_checks_pass and scheduler_evidence.get("ok") is True
        else "PENDING_SCHEDULED_VALIDATION" if all_checks_pass
        else "FAILED")
    result["snapshot_id"] = manifest.get("snapshot_id")
    result["remote_main_sha"] = main_sha
    result["snapshot_commit_sha"] = witness_sha
    result["remote_manifest_url"] = verify.get("raw_manifest")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=str(HERE.parents[1]))
    parser.add_argument("--date", default=None, help="London date (default: today in Europe/London)")
    args = parser.parse_args(argv)
    date = args.date or datetime.now(london._zone("Europe/London")).date().isoformat()
    result = certify(Path(args.repo).resolve(), date)
    if result["production_status"] == "SKIPPED_OUTSIDE_SCHEDULE_WINDOW":
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    out = Path(args.repo).resolve() / BASE / "certifications" / date / "london_0815_0840.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    temp = out.with_suffix(out.suffix + ".pending")
    temp.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8", newline="\n")
    temp.replace(out)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    print("EVIDENCE", out)
    return 0 if result["production_status"] == "PRODUCTION_VERIFIED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
