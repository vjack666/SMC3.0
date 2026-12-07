import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export_london as ex
import london_window as lw
import opening_m15 as om

DAY = "2026-11-25"
CUT = lw.resolve_cutoff(DAY, minute=30)["cutoff_utc_epoch"]
OFF = 7200


class MT5:
    TIMEFRAME_M15 = 15

    def __init__(self, opens):
        self.opens = opens
        self.calls = []

    def copy_rates_from_pos(self, sym, tf, start, count):
        self.calls.append((sym, tf, start, count))
        return [dict(time=o+OFF, open=1.1, high=1.3, low=1.0, close=1.2)
                for o in self.opens]


@pytest.mark.parametrize("opens,reason", [
    ([-1800, -900, 0], None), ([-1800, 0], "MISSING_M15_2"),
    ([-900, 0], "MISSING_M15_1"),
    ([-1800, -900, -900], "DUPLICATE_M15_2"),
    ([-1800-86400, -900-86400], "MISSING_M15_1"),
])
def test_positions(opens, reason):
    f = MT5([CUT+o for o in opens])
    p = om.collect(f, "EURUSD", CUT, OFF, CUT+300)
    assert f.calls[0][2] == 1
    if reason:
        assert p["reason"] == reason and not om.proof_valid(p, CUT)
    else:
        assert om.proof_valid(p, CUT)
        assert [x["open_utc_epoch"] for x in p["bars"]] == [CUT-1800, CUT-900]


def test_before_close_never_calls_mt5():
    f=MT5([CUT-1800,CUT-900])
    assert om.collect(f,"EURUSD",CUT,OFF,CUT-1)["reason"]=="BEFORE_CUTOFF"
    assert not f.calls


@pytest.mark.parametrize("day,hour", [(DAY,"08:30"),("2026-07-15","07:30")])
def test_gmt_bst_agreement(day,hour):
    cut=lw.resolve_cutoff(day,minute=30)["cutoff_utc_epoch"]
    assert cut == ex.expected_cutoff(day,cutoff_minute=30)
    assert om.label(cut)[11:16]==hour


def test_real_exporter_gate_and_hash(tmp_path):
    p=om.collect(MT5([CUT-1800,CUT-900]),"EURUSD",CUT,OFF,CUT+300)
    broken={**p,"bars":[p["bars"][0],{**p["bars"][1],"finalized":False}]}
    _,b=ex.export_snapshot(ex.synthetic_engine(),cutoff=CUT,london_date=DAY,out_dir=tmp_path,
      cutoff_minute=30,broker_offset=OFF,symbols=["EURUSD","GBPJPY","USDJPY"],
      opening_proofs={"EURUSD":p,"GBPJPY":broken,"USDJPY":p})
    m=b["manifest"]
    assert b["validation"]["ok"] and m["snapshot_id"].startswith("london0830_")
    assert m["symbols_exported"]==["EURUSD"]
    assert {r["symbol"]:r["reason"] for r in m["symbols_unavailable"]} == {
        "GBPJPY":"OPENING_PAIR_NOT_VERIFIED","USDJPY":"ENGINE_CUTOFF_NOT_CONFIRMED"}
    proof=tmp_path/"opening_m15.json"
    assert json.loads(proof.read_bytes())["per_symbol"]["EURUSD"]["engine_status"] == "CUTOFF_CONFIRMED"
    assert next(r for r in m["files"] if r["path"]==proof.name)["sha256"]==ex.sha256_lf(proof.read_bytes())
    assert not (tmp_path/"instruments"/"GBPJPY"/"analysis.json").exists()


def test_all_incomplete_is_fail(tmp_path):
    b=ex.build_bundle(ex.synthetic_engine(),cutoff=CUT,london_date=DAY,out_dir=tmp_path,
        cutoff_minute=30,broker_offset=OFF,symbols=["EURUSD"],opening_proofs={})
    assert b["validation"]["status"]=="FAIL"


def test_original_15_minute_compatible(tmp_path):
    b=ex.build_bundle(ex.synthetic_engine(),cutoff=CUT-900,london_date=DAY,out_dir=tmp_path,
        symbols=["EURUSD"])
    assert b["validation"]["ok"] and b["snapshot_id"].startswith("london0815_")
    assert "opening_m15.json" not in b["files"]


def test_future_engine_bars_not_used(tmp_path):
    p=om.collect(MT5([CUT-1800,CUT-900]),"EURUSD",CUT,OFF,CUT+300)
    engine=ex.synthetic_engine()
    real=engine.ict_chart
    def future(settings,symbol,frame,cutoff):
        x=real(settings,symbol,frame,cutoff)
        if frame=="H1":
            x["latest_closed"]=cutoff+900
        return x
    engine.ict_chart=future
    b=ex.build_bundle(engine,cutoff=CUT,london_date=DAY,out_dir=tmp_path,cutoff_minute=30,
       broker_offset=OFF,symbols=["EURUSD"],opening_proofs={"EURUSD":p})
    assert b["validation"]["status"] == "FAIL"
    assert b["manifest"]["symbols_unavailable"][0]["reason"] == "ENGINE_CUTOFF_NOT_CONFIRMED"
