"""Publicación y verificación remota de snapshots ICT 3.0 Londres.

Uso:
  python publish_london.py --repo <root> --folder reports/ict3_london --message "..."
  python publish_london.py --verify-only --sha <commit> --folder reports/ict3_london

Git usa el administrador de credenciales configurado; no se leen ni se imprimen tokens.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO_SLUG = "vjack666/SMC3.0"
BRANCH = "main"
API = "https://api.github.com"


def git_executable(environ=None):
    """Resolve Git safely even when a Windows background task has a slim PATH."""
    environ = os.environ if environ is None else environ
    configured = environ.get("ICT3_GIT_EXE")
    if configured:
        path = Path(configured)
        if not path.is_absolute() or not path.is_file():
            raise RuntimeError("ICT3_GIT_EXE debe indicar la ruta absoluta de un ejecutable Git existente")
        return str(path)
    executable = shutil.which("git", path=environ.get("PATH", ""))
    if executable and Path(executable).is_absolute():
        return executable
    if os.name == "nt":
        roots = (("ProgramFiles", "Git"), ("ProgramFiles(x86)", "Git"),
                 ("LOCALAPPDATA", "Programs/Git"))
        for name, subdir in roots:
            root = environ.get(name)
            if root:
                path = Path(root) / subdir / "cmd" / "git.exe"
                if path.is_absolute() and path.is_file():
                    return str(path)
    config = Path(__file__).resolve().parents[2] / "data" / "ict3_git_executable.txt"
    if os.name == "nt" and config.is_file():
        path = Path(config.read_text(encoding="utf-8-sig").strip())
        if path.is_absolute() and path.is_file() and path.name.lower() == "git.exe":
            return str(path)
    raise RuntimeError("Git no disponible para ICT3; configura ICT3_GIT_EXE en el entorno del servicio")


def run(cmd, *, cwd=None, input_bytes=None, env=None, secret=None):
    if cmd and cmd[0] == "git":
        cmd = [git_executable(env), *cmd[1:]]
    proc = subprocess.run(cmd, cwd=cwd, input=input_bytes, capture_output=True, env=env)
    out = proc.stdout.decode("utf-8", "replace")
    err = proc.stderr.decode("utf-8", "replace")
    if secret:
        out, err = out.replace(secret, "<token>"), err.replace(secret, "<token>")
    if proc.returncode:
        raise RuntimeError((err or out).strip()[:800])
    return out


def git_pathspec_bytes(paths):
    """Feed literal paths on stdin so Windows argv limits cannot truncate a snapshot."""
    if any(not p or "\0" in p for p in paths):
        raise ValueError("ruta de publicacion invalida")
    return ("\0".join(paths) + "\0").encode("utf-8")


def push_folder(repo_root, folder, message):
    if isinstance(folder, (list, tuple)):
        return push_paths(repo_root, list(folder), message)
    return push_paths(repo_root, [folder], message)


def push_paths(repo_root, paths, message):
    """Publish exactly the chosen files atop remote main from an isolated index."""
    repo_root = Path(repo_root).resolve()
    target = f"https://github.com/{REPO_SLUG}.git"
    allowed = []
    for raw in paths:
        path = Path(raw)
        if path.is_absolute() or path.drive or ".." in path.parts or not path.parts:
            raise ValueError("ruta de publicacion fuera del repositorio")
        rel = path.as_posix()
        if not (repo_root / path).resolve().is_relative_to(repo_root):
            raise ValueError("ruta de publicacion fuera del repositorio")
        allowed.append(rel)
    if not allowed:
        raise ValueError("no hay rutas de publicacion")
    git = git_executable()
    common = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never")
    def call(*args, env=common, input_bytes=None):
        return run([git, *args], cwd=repo_root, env=env, input_bytes=input_bytes)
    branch = "refs/heads/" + BRANCH
    def remote_sha():
        rows = call("ls-remote", "--exit-code", target, branch).split()
        if len(rows) != 2 or rows[1] != branch or len(rows[0]) != 40:
            raise RuntimeError("no se pudo comprobar el commit de main remoto")
        return rows[0]
    parent = remote_sha()
    with tempfile.TemporaryDirectory(prefix="ict3-london-index-") as temp:
        index = dict(common, GIT_INDEX_FILE=str(Path(temp) / "index"))
        call("fetch", "--no-tags", "--no-write-fetch-head", target, branch)
        call("read-tree", parent, env=index)
        call("--literal-pathspecs", "add", "-f", "--pathspec-from-file=-",
             "--pathspec-file-nul", env=index, input_bytes=git_pathspec_bytes(allowed))
        changed = call("diff", "--cached", "--name-only", "-z", parent, env=index).split("\0")
        if any(p and not any(p == q or p.startswith(q + "/") for q in allowed)
               for p in changed):
            raise RuntimeError("el indice aislado incluye archivos fuera de las rutas aprobadas")
        if not any(changed):
            if remote_sha() != parent:
                raise RuntimeError("main remoto avanzo durante el chequeo; reintentar")
            return parent
        latest_path = "reports/ict3_london/latest.json"
        if latest_path in allowed:
            # Enforce monotonic 08:15-only promotion against the current remote
            # parent, not a possibly stale local checkout. The push remains a
            # normal fast-forward, so a concurrent main update is rejected.
            candidate = json.loads((repo_root / latest_path).read_text(encoding="utf-8"))
            candidate_cutoff = candidate.get("snapshot_cutoff_london", "")
            if "T08:15:00" not in candidate_cutoff:
                raise RuntimeError("latest.json solo puede apuntar al corte Londres 08:15")
            try:
                remote_raw = call("show", f"{parent}:{latest_path}")
                current = json.loads(remote_raw)
            except RuntimeError:
                current = {}
            if (current.get("london_date", ""), current.get("snapshot_cutoff_utc") or 0) > (
                    candidate.get("london_date", ""), candidate.get("snapshot_cutoff_utc") or 0):
                raise RuntimeError("latest.json remoto ya apunta a un snapshot más reciente")
        tree = call("write-tree", env=index).strip()
        sha = call("commit-tree", tree, "-p", parent, "-m", message, env=index).strip()
        if remote_sha() != parent:
            raise RuntimeError("main remoto avanzo antes de publicar; reintentar")
        call("push", target, f"{sha}:{branch}", env=index)
        if remote_sha() != sha:
            raise RuntimeError("main remoto no confirma el commit publicado")
        return sha


def api_get(path):
    req = urllib.request.Request(API + path, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "ict3-london-publisher"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def remote_bytes(path, sha):
    # raw.githubusercontent.com pinned to an immutable commit SHA: public read,
    # no GitHub API rate limit, and no stale `main` CDN cache.
    quoted = urllib.parse.quote(path, safe="/")
    url = f"https://raw.githubusercontent.com/{REPO_SLUG}/{sha}/{quoted}"
    req = urllib.request.Request(url, headers={"User-Agent": "ict3-london-publisher"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read()


def verify(repo_root, folder, sha):
    root = Path(repo_root).resolve()
    manifest_path = root / folder / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = manifest.get("files", [])
    errors = []
    if json.loads(remote_bytes(folder + "/manifest.json", sha)) != manifest:
        errors.append(folder + "/manifest.json")

    def verify_entry(entry):
        rel = folder + "/" + entry["path"]
        raw = remote_bytes(rel, sha).replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        if (hashlib.sha256(raw).hexdigest() != entry["sha256"] or len(raw) != entry["bytes"]
                or (entry["path"] == "snapshot_global.md" and b"ICT" not in raw)):
            return rel
        return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        errors.extend(rel for rel in pool.map(verify_entry, entries) if rel)
    return {
        "ok": not errors, "sha": sha, "files_checked": len(manifest.get("files", [])),
        "errors": errors,
        "raw_readme": f"https://raw.githubusercontent.com/{REPO_SLUG}/{sha}/{folder}/snapshot_global.md",
        "raw_manifest": f"https://raw.githubusercontent.com/{REPO_SLUG}/{sha}/{folder}/manifest.json",
    }


def validated_snapshot_paths(repo, folder):
    """Validate bytes and publish only a single approved snapshot's listed files."""
    repo = Path(repo).resolve()
    root = (repo / folder).resolve()
    if root == repo or not root.is_relative_to(repo):
        raise ValueError("ruta de publicacion fuera del repositorio")
    manifest = json.loads((root / "manifest.json").read_bytes())
    validation = json.loads((root / "validation.json").read_bytes())
    if (manifest.get("validation_ok") is not True or manifest.get("validation_status") != "PASS"
            or validation.get("ok") is not True or validation.get("status") != "PASS"):
        raise ValueError("snapshot sin validacion PASS; no se publica")
    entries = manifest.get("files") or []
    names = {e["path"] for e in entries}
    if (len(entries) != manifest.get("file_count") or len(entries) != len(names)
            or "validation.json" not in names or {"manifest.json", "run_log.json"} & names):
        raise ValueError("manifiesto invalido o incompleto")
    paths = [(root / "manifest.json").relative_to(repo).as_posix()]
    for row in entries:
        rel = Path(row["path"])
        if rel.is_absolute() or rel.drive or ".." in rel.parts:
            raise ValueError("ruta de publicacion fuera del snapshot")
        path = root / rel
        if path.resolve() != path or not path.is_relative_to(root):
            raise ValueError("ruta de publicacion fuera del snapshot")
        raw = path.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        if len(raw) != row["bytes"] or hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("hash local no coincide: " + row["path"])
        paths.append(path.relative_to(repo).as_posix())
    return paths


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=".", help="repo root")
    parser.add_argument("--folder", required=True, help="one snapshot folder to publish/verify")
    parser.add_argument("--message", default="docs(ict3): publica snapshot Londres +15m")
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--sha", default=None, help="commit SHA to verify")
    args = parser.parse_args(argv)
    sha = args.sha or run(["git", "rev-parse", "HEAD"], cwd=args.repo).strip()
    if not args.verify_only:
        sha = push_paths(args.repo, validated_snapshot_paths(args.repo, args.folder), args.message)
    result = verify(args.repo, args.folder, sha)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
