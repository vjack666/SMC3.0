"""Publish the validated NY snapshot and prove latest on remote Git main."""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
LONDON_TOOLS = HERE.parent / "london"
sys.path.insert(0, str(LONDON_TOOLS))
import publish_london as publisher  # noqa: E402

BASE = "reports/ict3_newyork"
LATEST = BASE + "/latest.json"
REMOTE = "https://github.com/vjack666/SMC3.0.git"
BRANCH = "refs/heads/main"
SHA_RE = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")


def _json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf8")


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".publish-", delete=False) as f:
        pending = Path(f.name)
        f.write(_json_bytes(value))
    try:
        os.replace(pending, path)
    finally:
        pending.unlink(missing_ok=True)


def _env(**values):
    return dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never", **values)


def _run(repo, *args, env=None, input_bytes=None):
    return publisher.run(["git", *args], cwd=repo,
                         env=_env() if env is None else env, input_bytes=input_bytes)


def _git_bytes(repo, *args, input_bytes):
    # Preserve exact bytes for decimal strings, Unicode, hash and byte counts.
    env = _env()
    result = subprocess.run([publisher.git_executable(env), *args], cwd=repo, env=env,
                            input=input_bytes, capture_output=True, timeout=90)
    if result.returncode:
        raise RuntimeError("no se pudieron verificar los objetos Git de Nueva York")
    return result.stdout


def _sha(value):
    if not isinstance(value, str) or not SHA_RE.fullmatch(value):
        raise RuntimeError("Git main no devolvio un SHA valido")
    return value


def remote_main_sha(repo):
    out = _run(repo, "ls-remote", "--exit-code", REMOTE, BRANCH)
    rows = [line.split() for line in out.splitlines() if line.strip()]
    if len(rows) != 1 or len(rows[0]) != 2 or rows[0][1] != BRANCH:
        raise RuntimeError("Git main devolvio una referencia inesperada")
    return _sha(rows[0][0])


def _fetch_main(repo):
    # ls-remote is not proof the object exists locally (another checkout may
    # have advanced main). Fetch by URL without changing refs or FETCH_HEAD.
    tip = remote_main_sha(repo)
    _run(repo, "fetch", "--no-tags", "--no-write-fetch-head", REMOTE, BRANCH)
    _run(repo, "cat-file", "-e", f"{tip}^{{commit}}")
    if remote_main_sha(repo) != tip:
        raise RuntimeError("main remoto avanzo durante la lectura; reintentar")
    return tip


def _batch_blobs(repo, commit, paths):
    queries = [f"{_sha(commit)}:{p}".encode("utf8") for p in paths]
    data = io.BytesIO(_git_bytes(repo, "cat-file", "--batch", input_bytes=b"\n".join(queries) + b"\n"))
    out = {}
    for path, query in zip(paths, queries):
        header = data.readline().rstrip(b"\n")
        if header == query + b" missing":
            out[path] = None
            continue
        fields = header.split()
        if len(fields) != 3 or fields[1] != b"blob" or not fields[2].isdigit():
            raise RuntimeError("Git devolvio un objeto inesperado al verificar el snapshot")
        expected = int(fields[2])
        blob = data.read(expected)
        if len(blob) != expected or data.read(1) != b"\n":
            raise RuntimeError("Git devolvio contenido incompleto al verificar el snapshot")
        out[path] = blob
    if data.read(1):
        raise RuntimeError("Git devolvio objetos ajenos a la verificacion")
    return out


def _read_json(blob, description):
    if blob is None:
        raise RuntimeError(f"falta {description}")
    try:
        value = json.loads(blob)
    except (TypeError, ValueError) as exc:
        raise RuntimeError(f"JSON invalido en {description}") from exc
    if not isinstance(value, dict):
        raise RuntimeError(f"contrato invalido en {description}")
    return value


def _date(value):
    try:
        if date.fromisoformat(value).isoformat() == value:
            return value
    except (ValueError, TypeError):
        pass
    raise RuntimeError("fecha NY invalida")


def _folder(session_date):
    return f"{BASE}/snapshots/{_date(session_date)}/newyork_0815"


def _normal(blob):
    return blob.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def _manifest_entries(manifest, session_date):
    cutoff = manifest.get("snapshot_cutoff_new_york", "")
    if (manifest.get("session_date") != session_date or not isinstance(cutoff, str)
            or cutoff not in {f"{session_date}T08:15:00-05:00", f"{session_date}T08:15:00-04:00"}
            or not isinstance(manifest.get("snapshot_id"), str) or not manifest["snapshot_id"]):
        raise RuntimeError("fecha/corte/ID del manifiesto no coincide con NY +15m")
    entries = manifest.get("files")
    if not isinstance(entries, list) or not entries:
        raise RuntimeError("manifest NY sin archivos verificables")
    found = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise RuntimeError("entrada invalida en manifest NY")
        name = entry.get("path")
        if (not isinstance(name, str) or not name or not re.fullmatch(r"[a-zA-Z0-9_./-]+", name)
                or PurePosixPath(name).as_posix() != name or name.startswith(("/", "."))
                or any(p in {".", "..", ".git"} for p in name.split("/"))
                or name == "manifest.json" or name in found
                or not isinstance(entry.get("sha256"), str)
                or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])
                or type(entry.get("bytes")) is not int or entry["bytes"] < 0):
            raise RuntimeError("ruta/hash invalido o repetido en manifest NY")
        found[name] = entry
    if "validation.json" not in found:
        raise RuntimeError("manifest NY no incluye validation.json")
    return found


def _check_files(folder, entries, read):
    for name, entry in entries.items():
        blob = read(name)
        if blob is None:
            raise RuntimeError(f"faltante en snapshot verificado: {folder}/{name}")
        data = _normal(blob)
        if (len(data) != entry["bytes"] or hashlib.sha256(data).hexdigest() != entry["sha256"]
                or (name == "snapshot_global.md" and b"ICT" not in data)):
            raise RuntimeError(f"hash o tamano incorrecto en snapshot: {folder}/{name}")
    validation = _read_json(read("validation.json"), "validation NY")
    if validation.get("ok") is not True or validation.get("status") != "PASS":
        raise RuntimeError("validacion no PASS; se bloquea la publicacion")


def _verify_snapshot(repo, tip, session_date, *, manifest_raw=None, expected=None):
    folder = _folder(session_date)
    key = folder + "/manifest.json"
    if manifest_raw is None:
        manifest_raw = _batch_blobs(repo, tip, [key])[key]
    manifest = _read_json(manifest_raw, "manifest NY remoto")
    if manifest.get("publication") != "GITHUB_MAIN" or (expected is not None and manifest != expected):
        raise RuntimeError("snapshot remoto distinto del validado; no se sobrescribe")
    entries = _manifest_entries(manifest, session_date)
    blobs = _batch_blobs(repo, tip, [folder + "/" + n for n in entries])
    _check_files(folder, entries, lambda n: blobs[folder + "/" + n])
    return manifest, len(entries), hashlib.sha256(_normal(manifest_raw)).hexdigest()


def _verify_pointer(repo, tip, pointer):
    session_date = _date(pointer.get("session_date"))
    folder = _folder(session_date)
    witness = _sha(pointer.get("verified_commit"))
    if (pointer.get("status") != "VALIDATED" or pointer.get("validation_status") != "PASS"
            or pointer.get("path") != folder or pointer.get("manifest") != folder + "/manifest.json"):
        raise RuntimeError("contrato de latest NY remoto invalido")
    _run(repo, "merge-base", "--is-ancestor", witness, tip)
    if (_run(repo, "rev-parse", f"{witness}:{folder}").strip()
            != _run(repo, "rev-parse", f"{tip}:{folder}").strip()):
        raise RuntimeError("arbol del snapshot latest cambio despues de verificarlo")
    manifest, checked, digest = _verify_snapshot(repo, tip, session_date)
    if (pointer.get("files_verified") != checked or pointer.get("manifest_sha256") != digest
            or any(pointer.get(k) != manifest.get(k) for k in (
                "snapshot_id", "session_date", "snapshot_cutoff_new_york",
                "snapshot_cutoff_utc", "snapshot_cutoff_guayaquil"))):
        raise RuntimeError("latest NY remoto no coincide con su manifiesto y archivos")
    return {
        "status": "PUBLISHED", "session_date": session_date, "snapshot_id": manifest["snapshot_id"],
        "snapshot_commit": witness, "latest_commit": tip, "latest_path": LATEST,
        "files_verified": checked, "manifest_sha256": digest, "verified_remote": True,
    }


def _remote_pointer(repo, tip):
    raw = _batch_blobs(repo, tip, [LATEST])[LATEST]
    return None if raw is None else _read_json(raw, "latest NY remoto")


def verified_remote_publication(repo, session_date, *, allow_newer=False):
    """Return checked remote evidence, never a local pointer or cached claim."""
    _date(session_date)
    tip = _fetch_main(repo)
    latest = _remote_pointer(repo, tip)
    if latest is None:
        return None
    actual = _date(latest.get("session_date"))
    if actual < session_date or (actual > session_date and not allow_newer):
        return None
    result = _verify_pointer(repo, tip, latest)
    if actual > session_date:
        folder = _folder(session_date)
        key = folder + "/manifest.json"
        raw = _batch_blobs(repo, tip, [key])[key]
        if raw is None:
            return None
        manifest, count, digest = _verify_snapshot(repo, tip, session_date, manifest_raw=raw)
        snapshot_sha = _sha(_run(repo, "log", "-1", "--format=%H", tip, "--", folder).strip())
        result = {"status": "SUPERSEDED", "session_date": session_date,
                  "snapshot_id": manifest["snapshot_id"], "snapshot_commit": snapshot_sha,
                  "latest_session_date": actual, "latest_commit": tip,
                  "files_verified": count, "manifest_sha256": digest, "verified_remote": True}
    if remote_main_sha(repo) != tip:
        raise RuntimeError("main remoto avanzo durante la prueba del latest NY")
    return result


def commit_paths_to_main(repo, paths, parent_sha, message, *, overrides=None):
    """Commit only explicit expected paths, no worktree/index changes or force."""
    if _fetch_main(repo) != parent_sha:
        raise RuntimeError("GitHub main cambio durante la publicacion; reintentar")
    paths = list(paths)
    overrides = dict(overrides or {})
    if any(path not in paths for path in overrides):
        raise RuntimeError("contenido Git fuera del conjunto esperado")
    with tempfile.TemporaryDirectory(prefix="ict3-ny-index-") as tmp:
        env = _env(GIT_INDEX_FILE=str(Path(tmp) / "index"))
        _run(repo, "read-tree", parent_sha, env=env)
        entries = [p for p in paths if p not in overrides]
        if entries:
            _run(repo, "--literal-pathspecs", "add", "-f", "--pathspec-from-file=-",
                 "--pathspec-file-nul", env=env, input_bytes=publisher.git_pathspec_bytes(entries))
        for path, value in overrides.items():
            blob = _sha(_run(repo, "hash-object", "-w", "--stdin", env=env, input_bytes=value).strip())
            _run(repo, "update-index", "--add", "--cacheinfo", f"100644,{blob},{path}", env=env)
        changed = set(_run(repo, "diff", "--cached", "--name-only", "-z", parent_sha, env=env).split("\0")) - {""}
        if not changed:
            return parent_sha
        if changed - set(paths):
            raise RuntimeError("el indice aislado contiene rutas fuera del snapshot")
        tree = _sha(_run(repo, "write-tree", env=env).strip())
        commit = _sha(_run(repo, "commit-tree", tree, "-p", parent_sha, "-m", message, env=env).strip())
        _run(repo, "push", REMOTE, f"{commit}:{BRANCH}", env=env)
        confirmed = _fetch_main(repo)
        _run(repo, "merge-base", "--is-ancestor", commit, confirmed)
        return commit


def publish(repo, session_date):
    folder = _folder(session_date)
    snapshot = repo / folder
    manifest_path = snapshot / "manifest.json"
    manifest = _read_json(manifest_path.read_bytes(), "manifest NY local")
    entries = _manifest_entries(manifest, session_date)
    def read_local(name):
        path = snapshot / name
        if (not path.is_file() or path.is_symlink()
                or not path.resolve().is_relative_to(snapshot.resolve())):
            return None
        return path.read_bytes()
    _check_files(folder, entries, read_local)
    expected = dict(manifest, publication="GITHUB_MAIN")
    manifest_bytes = _json_bytes(expected)
    tip = _fetch_main(repo)
    latest = _remote_pointer(repo, tip)
    latest_proof = _verify_pointer(repo, tip, latest) if latest is not None else None
    if latest_proof and latest_proof["session_date"] == session_date:
        _verify_snapshot(repo, tip, session_date, expected=expected)
        if remote_main_sha(repo) != tip:
            raise RuntimeError("main remoto cambio; reintentar")
        write_json(repo / LATEST, latest)
        return latest_proof

    key = folder + "/manifest.json"
    existing = _batch_blobs(repo, tip, [key])[key]
    if existing is None:
        # Stage precisely the manifest's files; never a whole directory containing
        # incidental unlisted artifacts, and do not edit the local manifest.
        snapshot_sha = commit_paths_to_main(
            repo, [key, *(folder + "/" + n for n in entries)], tip,
            f"docs(ict3): publica snapshot NY +15m {session_date} ({manifest['snapshot_id']})",
            overrides={key: manifest_bytes},
        )
        tip = _fetch_main(repo)
        _run(repo, "merge-base", "--is-ancestor", snapshot_sha, tip)
    else:
        # Retry after a successful snapshot push and a failed pointer push. Find
        # the existing snapshot commit, even if another publisher advanced main.
        snapshot_sha = _sha(_run(repo, "log", "-1", "--format=%H", tip, "--", folder).strip())
    verified, count, digest = _verify_snapshot(repo, tip, session_date, expected=expected)
    if (_run(repo, "rev-parse", f"{snapshot_sha}:{folder}").strip()
            != _run(repo, "rev-parse", f"{tip}:{folder}").strip()):
        raise RuntimeError("el arbol del snapshot cambio durante la publicacion")

    latest = _remote_pointer(repo, tip)
    if latest is not None:
        latest_proof = _verify_pointer(repo, tip, latest)
        if latest_proof["session_date"] >= session_date:
            if remote_main_sha(repo) != tip:
                raise RuntimeError("main remoto cambio; reintentar")
            write_json(repo / LATEST, latest)
            if latest_proof["session_date"] == session_date:
                return latest_proof
            return {"status": "SUPERSEDED", "snapshot_id": verified["snapshot_id"],
                    "session_date": session_date, "snapshot_commit": snapshot_sha,
                    "latest_session_date": latest_proof["session_date"], "latest_commit": tip,
                    "verified_remote": True}

    pointer = {
        "status": "VALIDATED", "validation_status": "PASS", "files_verified": count,
        "snapshot_id": verified["snapshot_id"], "session_date": session_date,
        "snapshot_cutoff_new_york": verified["snapshot_cutoff_new_york"],
        "snapshot_cutoff_utc": verified["snapshot_cutoff_utc"],
        "snapshot_cutoff_guayaquil": verified["snapshot_cutoff_guayaquil"],
        "path": folder, "manifest": key, "verified_commit": snapshot_sha,
        "manifest_sha256": digest, "engine_mode": verified.get("engine_mode"),
        "broker_clock_offset_seconds": verified.get("broker_clock_offset_seconds"),
    }
    pointer_commit = commit_paths_to_main(
        repo, [LATEST], tip, f"docs(ict3): apunta latest NY al snapshot validado {session_date}",
        overrides={LATEST: _json_bytes(pointer)},
    )
    live = _fetch_main(repo)
    _run(repo, "merge-base", "--is-ancestor", pointer_commit, live)
    remote_latest = _remote_pointer(repo, live)
    if remote_latest != pointer:
        raise RuntimeError("latest NY remoto no coincide con el puntero publicado")
    proof = _verify_pointer(repo, live, remote_latest)
    if remote_main_sha(repo) != live:
        raise RuntimeError("main remoto cambio durante la verificacion; reintentar")
    write_json(repo / LATEST, remote_latest)
    return proof


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=str(HERE.parents[1]))
    parser.add_argument("--date", required=True, help="NY session date YYYY-MM-DD")
    args = parser.parse_args(argv)
    result = publish(Path(args.repo).resolve(), args.date)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] in {"PUBLISHED", "SUPERSEDED"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
