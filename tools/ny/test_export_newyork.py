"""Pruebas locales del contrato NY (sin MT5, sin red, sin publicación)."""
import sys
import importlib.util
import hashlib
import json
from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo
import pytest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))

import export_newyork as ny  # noqa: E402
import publish_newyork as pub  # noqa: E402


def test_bundle_is_invisible_until_all_snapshot_files_are_persisted(tmp_path, monkeypatch):
    destination = tmp_path / "newyork_0815"
    bundle = {"files": {"payload.json": b"{}"}, "manifest": {"snapshot_id": "fixture"}}
    with monkeypatch.context() as patcher:
        def interrupted(fd):
            assert not destination.exists()
            raise OSError("interrupted persistence")

        patcher.setattr(ny.os, "fsync", interrupted)
        with pytest.raises(OSError, match="interrupted"):
            ny.write_bundle(bundle, destination)
    assert not destination.exists()
    assert list(tmp_path.iterdir()) == []
    ny.write_bundle(bundle, destination)
    assert json.loads((destination / "manifest.json").read_bytes())["snapshot_id"] == "fixture"
    with pytest.raises(FileExistsError):
        ny.write_bundle(bundle, destination)


def test_opening_configured_08_ny_est():
    s = ny.resolve_session("2026-11-27")
    assert s["open_new_york"].endswith("08:00:00-05:00")
    assert s["open_utc"] == "2026-11-27T13:00:00+00:00"
    assert s["cutoff_utc"] == "2026-11-27T13:15:00+00:00"
    assert s["cutoff_guayaquil"].endswith("08:15:00-05:00")
    assert s["ny_tzname"] == "EST"


def test_dst_summer_uses_edt():
    s = ny.resolve_session("2026-07-15")
    assert s["open_utc"] == "2026-07-15T12:00:00+00:00"
    assert s["cutoff_utc"] == "2026-07-15T12:15:00+00:00"
    assert s["ny_tzname"] == "EDT"
    assert s["cutoff_guayaquil"].endswith("07:15:00-05:00")


def test_broker_clock_conversion():
    assert ny.mt5_clock(1795785300, 7200) == "2026-11-27T15:15:00Z"
    assert ny.mt5_clock(None, 7200) is None


def test_first_closed_m15_proof_contract():
    cutoff = ny.resolve_session("2026-11-27")["cutoff_utc_epoch"]
    bar = {
        "open_utc_epoch": cutoff - 900, "close_utc_epoch": cutoff,
        "open_utc": ny.ex.iso_utc(cutoff - 900), "close_utc": ny.ex.iso_utc(cutoff),
        "finalized": True, "open": 1.105, "high": 1.108, "low": 1.102, "close": 1.104,
    }
    proof = {"status": "VERIFIED", "bars": [bar]}
    assert ny.opening_proof_valid(proof, cutoff)
    late = dict(bar, close_utc_epoch=cutoff + 900,
                close_utc=ny.ex.iso_utc(cutoff + 900))
    assert not ny.opening_proof_valid({"status": "VERIFIED", "bars": [late]}, cutoff)
    assert not ny.opening_proof_valid({"status": "VERIFIED", "bars": [bar, bar]}, cutoff)


@pytest.mark.parametrize("identity", ["unchanged", "changed", "scoped"])
def test_capture_binds_opening_to_one_canonical_feed(monkeypatch, identity):
    from contextlib import contextmanager

    config = {"fixture": "initial"}
    if identity == "scoped":
        config["state_scope"] = "account-v1"
    selected = []
    mt5 = object()
    opening = object()
    expected = object()

    @contextmanager
    def connection(settings):
        selected.append(settings)
        yield
        if identity == "changed":
            raise RuntimeError("MT5 account mismatch")

    def collect(api, symbols, session, observed_at):
        assert api is mt5
        assert symbols == ["EURUSD"]
        config["fixture"] = "changed on disk"
        return opening

    def build(engine, symbols, session, observed_at, evidence, *, capture_settings):
        assert identity == "unchanged"
        assert capture_settings is selected[0]
        assert capture_settings == {"fixture": "initial"}
        assert evidence is opening
        return expected

    monkeypatch.setitem(sys.modules, "diario", SimpleNamespace(connection=connection, mt5=mt5))
    monkeypatch.setattr(ny, "collect_opening_context", collect)
    monkeypatch.setattr(ny, "build_bundle_newyork", build)
    engine = SimpleNamespace(config=lambda: config, MT5_SYMBOLS=("EURUSD",))

    if identity == "unchanged":
        assert ny.capture_bundle(engine, {}, 0) is expected
    elif identity == "changed":
        with pytest.raises(RuntimeError, match="MT5 account mismatch"):
            ny.capture_bundle(engine, {}, 0)
    else:
        with pytest.raises(RuntimeError, match="fuente MT5 aislada"):
            ny.capture_bundle(engine, {}, 0)
        assert selected == []


SESSION = "2026-11-30"
NY_NOW = datetime(2026, 11, 30, 8, 17, tzinfo=ZoneInfo("America/New_York"))


def make_local_snapshot(work, session=SESSION):
    folder=pub._folder(session)
    snapshot=work/folder
    snapshot.mkdir(parents=True)
    files={"validation.json": b'{"ok":true,"status":"PASS"}',
           "snapshot_global.md": b'ICT snapshot offline\\n'}
    for name,body in files.items():
        (snapshot/name).write_bytes(body)
    manifest={"session_date":session,"snapshot_id":"ny-test-"+session,
              "publication":"LOCAL_ONLY","snapshot_cutoff_new_york":session+"T08:15:00-05:00",
              "snapshot_cutoff_utc":session+"T13:15:00Z",
              "snapshot_cutoff_guayaquil":session+"T08:15:00-05:00",
              "engine_mode":"OBSERVE_ONLY_NO_ORDER","broker_clock_offset_seconds":7200,
              "files":[{"path":p,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
                       for p,b in files.items()]}
    (snapshot/"manifest.json").write_text(json.dumps(manifest),encoding="utf8")
    (snapshot/"not-in-manifest.txt").write_text("not for upload",encoding="utf8")
    return manifest


@pytest.fixture
def remote_git(tmp_path, monkeypatch):
    git=pub.publisher.git_executable()
    def call(cwd,*args):
        return pub.publisher.run([git,*args],cwd=cwd).strip()
    remote=(tmp_path/"remote.git")
    work=(tmp_path/"work")
    work.mkdir(); remote.mkdir()
    call(remote,"init","--bare","--initial-branch=main")
    call(work,"init","--initial-branch=main")
    for field,val in (("user.name","NY Test"),("user.email","ny-test@localhost")):
        call(work,"config",field,val)
    (work/"seed.txt").write_text("seed",encoding="utf8")
    call(work,"add","seed.txt");call(work,"commit","-m","seed")
    # Actual local Git transport, never github.com.
    remote_uri=remote.as_uri()
    call(work,"push",remote_uri,"HEAD:refs/heads/main")
    head=call(work,"rev-parse","HEAD")
    call(work,"switch","-c","unrelated-user-branch")
    (work/"user.txt").write_text("leave me",encoding="utf8")
    call(work,"add","user.txt")
    index=call(work,"diff","--cached","--name-only")
    manifest=make_local_snapshot(work)
    monkeypatch.setattr(pub,"REMOTE",remote_uri)
    with patch.object(pub.publisher,"remote_bytes",side_effect=AssertionError("internet prohibited")):
        yield work,remote,call,head,index,manifest


def test_remote_parent_fetched_and_exact_paths_preserve_user_index(remote_git):
    work,remote,git,head,index,manifest=remote_git
    writer=work.parent/"other"
    git(work.parent,"clone",remote.as_uri(),str(writer))
    git(writer,"config","user.name","Concurrent Publisher")
    git(writer,"config","user.email","other@localhost")
    (writer/"advance.txt").write_text("on remote only",encoding="utf8")
    git(writer,"add","advance.txt");git(writer,"commit","-m","advance main")
    git(writer,"push",remote.as_uri(),"HEAD:refs/heads/main")
    remote_parent=git(remote,"rev-parse","main")
    with pytest.raises(RuntimeError):
        git(work,"cat-file","-e",remote_parent)
    initial_bytes=(work/pub._folder(SESSION)/"manifest.json").read_bytes()
    proof=pub.publish(work,SESSION)
    assert proof["verified_remote"] and proof["snapshot_id"]==manifest["snapshot_id"]
    assert git(remote,"rev-parse",proof["snapshot_commit"]+"^")==remote_parent
    assert git(remote,"rev-parse",proof["latest_commit"]+"^")==proof["snapshot_commit"]
    assert git(work,"rev-parse","HEAD")==head
    assert git(work,"branch","--show-current")=="unrelated-user-branch"
    assert git(work,"diff","--cached","--name-only")==index
    assert "advance.txt" in git(remote,"ls-tree","-r","--name-only","main")
    assert "not-in-manifest" not in git(remote,"ls-tree","-r","--name-only","main")
    assert (work/pub._folder(SESSION)/"manifest.json").read_bytes()==initial_bytes
    assert pub.verified_remote_publication(work,SESSION)==proof


def test_scheduler_does_not_trust_local_latest_and_retries_pointer_only(remote_git,monkeypatch):
    from motor_smc.ny_snapshot import NewYorkSnapshotService
    spec=importlib.util.spec_from_file_location("ny_runner_fixture",Path(__file__).with_name("run_daily.py"))
    runner=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    work,remote,git,head,index,manifest=remote_git
    fake={"session_date":SESSION,"status":"VALIDATED","validation_status":"PASS",
          "verified_commit":head,"snapshot_id":"forged-local-claim"}
    pub.write_json(work/pub.LATEST,fake)
    original=pub._run
    pushes=[]
    def remote_with_interruption(repo,*args,**kwargs):
        if args[0]=="push":
            pushes.append(args)
            assert "-f" not in args and "--force" not in " ".join(args)
            if len(pushes)==2:
                raise RuntimeError("broken connection during latest push")
        return original(repo,*args,**kwargs)
    monkeypatch.setattr(pub,"_run",remote_with_interruption)
    work_calls=[]
    def scheduled(work,*,scheduled):
        work_calls.append(scheduled)
        return runner.run_current_session(work,scheduled=scheduled,now_epoch=int(NY_NOW.timestamp()),
                                          session_date=SESSION)
    svc=NewYorkSnapshotService(work,runner=scheduled)
    assert svc._already_published(SESSION) is None
    svc._attempt(NY_NOW,SESSION)
    assert svc.status()["state"]=="FAILED"
    assert svc.status()["verified_remote"] is False
    assert svc._last_run_date is None
    assert json.loads((work/pub.LATEST).read_bytes())==fake
    snapshot_commit=git(remote,"rev-parse","main")
    assert git(remote,"rev-list","--count",snapshot_commit)== "2"
    with pytest.raises(RuntimeError):
        git(remote,"cat-file","-e","main:"+pub.LATEST)
    svc._attempt(NY_NOW,SESSION)
    assert svc.status()["state"]=="PUBLISHED"
    assert svc.status()["verified_remote"] is True
    tip=git(remote,"rev-parse","main")
    assert git(remote,"rev-parse","main^")==snapshot_commit
    assert git(remote,"rev-list","--count",tip)=="3"
    assert len(pushes)==3 and len(work_calls)==2
    assert json.loads((work/pub.LATEST).read_bytes())["verified_commit"]==snapshot_commit
    restarted=NewYorkSnapshotService(work,runner=lambda *a,**k:pytest.fail("duplicate run"))
    restarted._attempt(NY_NOW,SESSION)
    assert restarted.status()["state"]=="SKIPPED_ALREADY_PUBLISHED"
    assert restarted.status()["latest_commit"]==tip
    assert len(pushes)==3 and git(work,"diff","--cached","--name-only")==index


def test_scheduler_rejects_runner_claim_without_remote_proof(remote_git):
    from motor_smc.ny_snapshot import NewYorkSnapshotService
    work,_,_,_,_,manifest=remote_git
    mock=NewYorkSnapshotService(work,runner=lambda *a,**k:{
        "status":"PUBLISHED","snapshot_id":manifest["snapshot_id"],"verified_remote":True})
    mock._attempt(NY_NOW,SESSION)
    assert mock.status()["state"]=="FAILED" and not mock.status()["verified_remote"]


def test_actual_scheduler_module_does_not_use_generic_london_name(tmp_path,monkeypatch):
    from motor_smc.ny_snapshot import NewYorkSnapshotService
    path=tmp_path/"tools"/"ny";path.mkdir(parents=True)
    (path/"run_daily.py").write_text("def run_current_session(*a,**k): return 'NY'\n",encoding="utf8")
    monkeypatch.setitem(sys.modules,"run_daily",SimpleNamespace(run_current_session=lambda:"London"))
    svc=NewYorkSnapshotService(tmp_path)
    assert svc._invoke()()=="NY"


def test_remote_pointer_with_bad_manifest_hash_never_proves_publication(remote_git):
    work,remote,git,_,_,_=remote_git
    valid=pub.publish(work,SESSION)
    assert valid["verified_remote"]
    writer=work.parent/"corrupt"
    git(work.parent,"clone",remote.as_uri(),str(writer))
    git(writer,"config","user.name","Invalid Test")
    git(writer,"config","user.email","invalid@localhost")
    remote_pointer=json.loads((writer/pub.LATEST).read_bytes())
    remote_pointer["manifest_sha256"]="0"*64
    pub.write_json(writer/pub.LATEST,remote_pointer)
    git(writer,"add","--",pub.LATEST)
    git(writer,"commit","-m","corrupt pointer for fail-closed test")
    git(writer,"push",remote.as_uri(),"HEAD:refs/heads/main")
    tip=git(remote,"rev-parse","main")
    with pytest.raises(RuntimeError,match="latest NY remoto no coincide"):
        pub.verified_remote_publication(work,SESSION)
    with pytest.raises(RuntimeError,match="latest NY remoto no coincide"):
        pub.publish(work,SESSION)
    assert git(remote,"rev-parse","main")==tip
