"""Publicación y verificación remota de snapshots ICT 3.0.

Uso:
  python publish_london.py --repo <root> --folder <snapshot> --sha <commit> --verify-only

Git usa el administrador de credenciales configurado; no se leen ni se imprimen tokens.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import export_london as exporter
import session_certification as certification

REPO_SLUG = "vjack666/SMC3.0"
BRANCH = "main"
SHA = re.compile(r"[0-9a-f]{40}\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")


def run(cmd, *, cwd=None, input_bytes=None, env=None, secret=None):
    proc = subprocess.run(cmd, cwd=cwd, input=input_bytes, capture_output=True, env=env)
    out = proc.stdout.decode("utf-8", "replace")
    err = proc.stderr.decode("utf-8", "replace")
    if secret:
        out, err = out.replace(secret, "<token>"), err.replace(secret, "<token>")
    if proc.returncode:
        raise RuntimeError((err or out).strip()[:800])
    return out


def push_folder(repo_root, folder, message):
    if isinstance(folder, (list, tuple)):
        return push_paths(repo_root, list(folder), message)
    return push_paths(repo_root, [folder], message)


def push_paths(repo_root, paths, message, *, expected_head=None):
    repo_root = Path(repo_root).resolve()
    target = f"https://github.com/{REPO_SLUG}.git"
    allowed = tuple(p.rstrip("/") for p in paths)
    def check_staged(env=None):
        staged = run(["git", "diff", "--cached", "--name-only", "-z"], cwd=repo_root, env=env)
        if any(not any(line == p or line.startswith(p + "/") for p in allowed)
               for line in staged.split("\0") if line):
            raise RuntimeError("el staged incluye archivos fuera de " + repr(paths))
        return bool(staged)
    check_staged()
    head = run(["git", "rev-parse", "HEAD"], cwd=repo_root).strip()
    remote = run(["git", "ls-remote", "--exit-code", target, "refs/heads/" + BRANCH],
                 cwd=repo_root).split()[0]
    if head != remote or (expected_head is not None and head != expected_head):
        raise RuntimeError("HEAD local no coincide con main remoto; no se publican commits ajenos")
    with TemporaryDirectory() as temporary:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(temporary) / "index"),
                   GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never")
        run(["git", "read-tree", head], cwd=repo_root, env=env)
        run(["git", "add", "--", *paths], cwd=repo_root, env=env)
        if not check_staged(env):
            raise RuntimeError("no hay archivos nuevos para publicar")
        tree = run(["git", "write-tree"], cwd=repo_root, env=env).strip()
        sha = run(["git", "commit-tree", tree, "-p", head, "-m", message], cwd=repo_root, env=env).strip()
        try:
            run(["git", "push", target, f"{sha}:refs/heads/{BRANCH}"], cwd=repo_root, env=env)
        except RuntimeError:
            # A transport error can arrive after the server accepted the commit.
            if remote_head(repo_root) != sha:
                raise
    run(["git", "update-ref", "HEAD", sha, head], cwd=repo_root)
    run(["git", "reset", "-q", "HEAD", "--", *paths], cwd=repo_root)
    return sha


def remote_head(repo_root=None):
    target = f"https://github.com/{REPO_SLUG}.git"
    rows = run(["git", "ls-remote", "--exit-code", target, f"refs/heads/{BRANCH}"],
               cwd=repo_root).split()
    if len(rows) != 2 or not SHA.fullmatch(rows[0]) or rows[1] != f"refs/heads/{BRANCH}":
        raise RuntimeError("no se pudo fijar el SHA de main remoto")
    return rows[0]


def remote_bytes(path, sha):
    # raw.githubusercontent.com pinned to an immutable commit SHA: public read,
    # no GitHub API rate limit, and no stale `main` CDN cache.
    quoted = urllib.parse.quote(path, safe="/")
    url = f"https://raw.githubusercontent.com/{REPO_SLUG}/{sha}/{quoted}"
    req = urllib.request.Request(url, headers={"User-Agent": "ict3-london-publisher"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read()


def _json(raw):
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("artefacto JSON inválido")
    return value


def _safe_artifact_path(path):
    return (isinstance(path, str)
            and not any(part in {"", ".", "..", ".git"} for part in path.lower().split("/"))
            and all(char not in path for char in "\\:\0"))


def _inventory(manifest):
    entries = manifest.get("files", [])
    if not entries or len(entries) != manifest.get("file_count"):
        raise ValueError("inventario de artefactos incompleto")
    paths = set()
    for entry in entries:
        rel = entry["path"]
        if (not _safe_artifact_path(rel) or rel.lower() in paths or rel == "manifest.json"
                or type(entry["bytes"]) is not int or entry["bytes"] <= 0
                or not SHA256.fullmatch(entry["sha256"])):
            raise ValueError("entrada inválida o duplicada en el inventario")
        paths.add(rel.lower())
    if sum(entry["bytes"] for entry in entries) != manifest.get("total_bytes"):
        raise ValueError("total de bytes del inventario inconsistente")
    if not exporter.manifest_payload_budget_ok(manifest):
        raise ValueError("el inventario excede el límite de bytes del paquete")
    return entries


def verify_bundle(folder, sha, *, manifest_digest=None, expected_paths=None):
    """Verify every named artifact at one immutable remote commit."""
    if not SHA.fullmatch(sha) or not _safe_artifact_path(folder):
        raise ValueError("ruta de snapshot o SHA inválido")
    manifest_raw = remote_bytes(folder + "/manifest.json", sha)
    digest = hashlib.sha256(manifest_raw).hexdigest()
    if manifest_digest is not None and manifest_digest != digest:
        raise ValueError("el hash remoto de manifest.json no coincide")
    manifest = _json(manifest_raw)
    entries = _inventory(manifest)
    if expected_paths is None:
        expected_paths = certification.artifact_paths(manifest)
    if expected_paths is not None and {entry["path"] for entry in entries} != expected_paths:
        raise ValueError("el manifest remoto no incluye los artefactos requeridos")

    def verify_entry(entry):
        rel = folder + "/" + entry["path"]
        raw = exporter.artifact_hash_bytes(entry["path"], remote_bytes(rel, sha))
        if hashlib.sha256(raw).hexdigest() != entry["sha256"] or len(raw) != entry["bytes"]:
            return entry["path"], None, rel
        if expected_paths is not None and _is_instrument_evidence(entry["path"]):
            if not certification.instrument_artifact_valid(
                    entry["path"], _json(raw), _instrument_cutoff(manifest, entry["path"])):
                return entry["path"], None, rel
        evidence = _json(raw) if entry["path"] in certification.EVIDENCE_FILES else None
        return entry["path"], evidence, None

    with ThreadPoolExecutor(max_workers=8) as pool:
        records = list(pool.map(verify_entry, entries))
    errors = [error for _, _, error in records if error]
    return {
        "ok": not errors, "sha": sha, "files_checked": len(entries), "errors": errors,
        "manifest": manifest, "manifest_sha256": digest,
        "evidence": {path: evidence for path, evidence, _ in records if evidence is not None},
        "raw_readme": f"https://raw.githubusercontent.com/{REPO_SLUG}/{sha}/{folder}/snapshot_global.md",
        "raw_manifest": f"https://raw.githubusercontent.com/{REPO_SLUG}/{sha}/{folder}/manifest.json",
    }


def verify(repo_root, folder, sha):
    expected = hashlib.sha256((Path(repo_root) / folder / "manifest.json").read_bytes()).hexdigest()
    return verify_bundle(folder, sha, manifest_digest=expected)


def _assert_promotable(window, day, manifest, evidence):
    result = certification.assess(window, day, manifest, evidence)
    if not result.get("promotable"):
        failed = sorted(name for name, ok in result["checks"].items() if not ok)
        raise ValueError(
            f"publicación bloqueada ({result.get('technical_status')}, "
            f"{result.get('coverage_status')}, {result['symbols_verified']}/33), controles={failed}"
        )
    return result


def _assert_eligible(window, day, manifest, evidence):
    result = certification.assess(window, day, manifest, evidence)
    if not result.get("eligible"):
        raise ValueError(
            f"lectura canónica bloqueada ({result.get('technical_status')}, "
            f"{result.get('coverage_status')}, {result.get('symbols_verified')}/33)"
        )
    return result


def _partial_latest_result(window, session_date, main_sha):
    """Verify a current, technically sound partial package without GPT approval."""
    day = date.fromisoformat(str(session_date))
    folder = certification.folder_for(window, day)
    latest = _json(remote_bytes(window.latest_path, main_sha))
    cutoff = int(window.cutoff(day).timestamp())
    sha = latest.get("verified_commit", "")
    digest = latest.get("manifest_sha256", "")
    if (latest.get("status") != "CANONICAL_PARTIAL" or latest.get("advance_gpt") is not False
            or latest.get("coverage_status") != "PARTIAL" or latest.get("technical_status") != "PASS"
            or latest.get("validation_status") != "PASS" or latest.get("session") != window.name
            or latest.get("session_date") != str(day) or latest.get("snapshot_cutoff_utc") != cutoff
            or latest.get("path") != folder or latest.get("manifest") != folder + "/manifest.json"
            or not isinstance(sha, str) or not SHA.fullmatch(sha)
            or not isinstance(digest, str) or not SHA256.fullmatch(digest)):
        raise ValueError("latest remoto no identifica el paquete parcial actual")
    remote = verify_bundle(folder, sha, manifest_digest=digest)
    if not remote["ok"]:
        raise ValueError("falló la verificación remota del paquete parcial")
    assessment = certification.assess(window, day, remote["manifest"], remote["evidence"])
    if (not assessment.get("promotable") or assessment.get("technical_status") != "PASS"
            or assessment.get("coverage_status") != "PARTIAL"
            or latest.get("snapshot_id") != remote["manifest"].get("snapshot_id")
            or latest.get("symbols_verified") != assessment.get("symbols_verified")
            or latest.get("files_verified") != remote["files_checked"]):
        raise ValueError("latest parcial no concuerda con la evidencia remota")
    return {"advance_gpt": False, "status": "CANONICAL_PARTIAL", "errors": [],
            "latest": latest, "main_sha": main_sha, "coverage_status": "PARTIAL",
            "technical_status": "PASS", "assessment": assessment,
            "raw_manifest": remote["raw_manifest"], "raw_readme": remote["raw_readme"]}


def _is_instrument_evidence(path):
    return path.startswith("instruments/") and path.endswith(("/analysis.json", "/events.json"))


def _instrument_cutoff(manifest, path):
    symbol = path.split("/")[1]
    return manifest.get("provider_by_symbol", {}).get(symbol, {}).get(
        "engine_cutoff", manifest.get("engine_cutoff"))


def _certified_result(window, session_date, main_sha):
    day = date.fromisoformat(str(session_date))
    folder = certification.folder_for(window, day)
    latest = _json(remote_bytes(window.latest_path, main_sha))
    cutoff = int(window.cutoff(day).timestamp())
    sha = latest.get("verified_commit", "")
    digest = latest.get("manifest_sha256", "")
    if (not window.is_weekday(day) or latest.get("status") != certification.CERTIFIED
            or latest.get("advance_gpt") is not True or latest.get("session") != window.name
            or latest.get("session_date") != str(day) or latest.get("snapshot_cutoff_utc") != cutoff
            or latest.get("path") != folder or latest.get("manifest") != folder + "/manifest.json"
            or not isinstance(sha, str) or not SHA.fullmatch(sha)
            or not isinstance(digest, str) or not SHA256.fullmatch(digest)):
        raise ValueError("latest remoto no certifica la sesión solicitada")
    verified_at = datetime.fromisoformat(latest["verified_at_utc"].replace("Z", "+00:00"))
    if verified_at.tzinfo is None or not window.capture_at(day) <= verified_at < window.read_at(day):
        raise ValueError("la verificación remota consta fuera de la ventana de publicación")
    # Main itself must contain the exact same manifest referenced by latest.
    pinned_main_manifest = remote_bytes(folder + "/manifest.json", main_sha)
    if hashlib.sha256(pinned_main_manifest).hexdigest() != digest:
        raise ValueError("el manifest fijado en main no coincide con latest")
    remote = verify_bundle(folder, sha, manifest_digest=digest)
    if not remote["ok"]:
        raise ValueError("falló la verificación de artefactos remotos")
    _assert_eligible(window, day, remote["manifest"], remote["evidence"])
    if (latest.get("snapshot_id") != remote["manifest"].get("snapshot_id")
            or latest.get("files_verified") != remote["files_checked"]
            or latest.get("symbols_verified") != certification.CATALOG_SIZE
            or latest.get("engine_mode") != exporter.EXPECTED_MODE
            or latest.get("entry_authorized") is not False):
        raise ValueError("latest no concuerda con la evidencia remota")
    return {"advance_gpt": True, "status": certification.CERTIFIED, "errors": [],
            "latest": latest, "main_sha": main_sha, "raw_manifest": remote["raw_manifest"],
            "raw_readme": remote["raw_readme"]}


def certify_latest(window, session_date, *, main_sha=None):
    """Reader gate. A legacy, stale, partial or unverifiable pointer fails closed."""
    try:
        sha = remote_head() if main_sha is None else main_sha
        if not isinstance(sha, str) or not SHA.fullmatch(sha):
            raise ValueError("SHA remoto inválido")
        return _certified_result(window, session_date, sha)
    except (OSError, TimeoutError, RuntimeError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return {"advance_gpt": False, "status": "CANONICAL_BLOCKED", "errors": [str(exc)[:240]]}


def promote(repo_root, window, session_date):
    """Publish a complete session and point latest at the verified remote bytes."""
    repo = Path(repo_root).resolve()
    day = date.fromisoformat(str(session_date))
    folder = certification.folder_for(window, day)
    snapshot = repo / folder
    manifest_raw = (snapshot / "manifest.json").read_bytes()
    manifest = _json(manifest_raw)
    entries = _inventory(manifest)
    evidence = {path: _json((snapshot / path).read_bytes()) for path in certification.EVIDENCE_FILES}
    assessment = _assert_promotable(window, day, manifest, evidence)
    if {path.relative_to(snapshot).as_posix() for path in snapshot.rglob("*") if path.is_file()} != (
            certification.artifact_paths(manifest) | {"manifest.json"}):
        raise ValueError("la carpeta canónica contiene archivos fuera del inventario")
    for entry in entries:
        raw = exporter.artifact_hash_bytes(entry["path"], (snapshot / entry["path"]).read_bytes())
        if len(raw) != entry["bytes"] or hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise ValueError(f"hash local inválido: {entry['path']}")
        if (_is_instrument_evidence(entry["path"])
                and not certification.instrument_artifact_valid(
                    entry["path"], _json(raw), _instrument_cutoff(manifest, entry["path"]))):
            raise ValueError(f"evidencia local de motor inválida: {entry['path']}")

    main_sha = remote_head(repo)
    try:
        old = _json(remote_bytes(window.latest_path, main_sha))
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        old = {}
    prior_date = old.get("session_date", old.get("london_date", ""))
    if prior_date and date.fromisoformat(prior_date) > day:
        raise ValueError("latest remoto ya apunta a una fecha posterior")
    if prior_date == str(day) and old.get("status") == certification.CERTIFIED:
        return _certified_result(window, day, main_sha)
    if prior_date == str(day) and old.get("status") == "CANONICAL_PARTIAL":
        return _partial_latest_result(window, day, main_sha)
    if datetime.now(timezone.utc) >= window.read_at(day):
        raise ValueError("ventana de publicación canónica vencida")

    digest = hashlib.sha256(manifest_raw).hexdigest()
    try:
        found = remote_bytes(folder + "/manifest.json", main_sha)
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        sha = push_paths(repo, [folder], f"docs(ict3): snapshot {window.name} {day}",
                         expected_head=main_sha)
    else:
        if hashlib.sha256(found).hexdigest() != digest:
            raise ValueError("ya existe un snapshot remoto diferente en la carpeta de la sesión")
        sha = main_sha
    remote = verify_bundle(folder, sha, manifest_digest=digest)
    if not remote["ok"]:
        raise ValueError("falló la verificación remota; se conserva latest")
    assessment = _assert_promotable(window, day, remote["manifest"], remote["evidence"])
    verified_at = datetime.now(timezone.utc)
    if verified_at >= window.read_at(day):
        raise ValueError("verificación completada fuera de plazo; se conserva latest")
    full = assessment.get("coverage_status") == "FULL"
    latest = {
        "status": certification.CERTIFIED if full else "CANONICAL_PARTIAL",
        "advance_gpt": full, "session": window.name,
        "session_date": str(day), "snapshot_id": manifest["snapshot_id"], "entry_authorized": False,
        "snapshot_cutoff_utc": manifest["snapshot_cutoff_utc"], "engine_mode": manifest["engine_mode"],
        "snapshot_cutoff_utc_iso": manifest["snapshot_cutoff_utc_iso"],
        "snapshot_cutoff_local": manifest["snapshot_cutoff_local"],
        "snapshot_cutoff_guayaquil": manifest["snapshot_cutoff_guayaquil"],
        **({"london_date": str(day), "snapshot_cutoff_london": manifest["snapshot_cutoff_london"]}
           if window.name.startswith("london_") else
           {"snapshot_cutoff_new_york": manifest["snapshot_cutoff_new_york"]}),
        "broker_clock_offset_seconds": manifest["broker_clock_offset_seconds"],
        "path": folder, "manifest": folder + "/manifest.json", "manifest_sha256": digest,
        "verified_commit": sha, "files_verified": remote["files_checked"],
        "symbols_verified": assessment["symbols_verified"], "validation_status": "PASS",
        "technical_status": assessment["technical_status"],
        "coverage_status": assessment["coverage_status"],
        "verified_at_utc": verified_at.isoformat(),
    }
    pointer = repo / window.latest_path
    previous = pointer.read_bytes() if pointer.exists() else None
    pointer.write_bytes(exporter.json_bytes(latest))
    try:
        pointer_sha = push_paths(repo, [window.latest_path], f"docs(ict3): certifica {window.name} {day}",
                                 expected_head=sha)
    except (RuntimeError, OSError):
        if previous is None:
            pointer.unlink(missing_ok=True)
        else:
            pointer.write_bytes(previous)
        raise
    if _json(remote_bytes(window.latest_path, pointer_sha)) != latest:
        raise ValueError("latest publicado no coincide con la certificación")
    return {"advance_gpt": full,
            "status": certification.CERTIFIED if full else "CANONICAL_PARTIAL", "errors": [],
            "latest": latest, "main_sha": pointer_sha, "raw_manifest": remote["raw_manifest"],
            "raw_readme": remote["raw_readme"], "technical_status": assessment["technical_status"],
            "coverage_status": assessment["coverage_status"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=".", help="repo root")
    parser.add_argument("--folder", default="reports/ict3_london", help="folder to publish/verify")
    parser.add_argument("--verify-only", action="store_true", required=True)
    parser.add_argument("--sha", default=None, help="commit SHA to verify")
    args = parser.parse_args(argv)
    sha = args.sha or run(["git", "rev-parse", "HEAD"], cwd=args.repo).strip()
    result = verify(args.repo, args.folder, sha)
    print(json.dumps({key: value for key, value in result.items() if key not in {"manifest", "evidence"}},
                     ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
