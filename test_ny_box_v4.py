"""Boundary, leakage, and CLI archive-replay tests. No MetaTrader access."""
import csv
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ny_box_v4_core import (Bar, M5, M15, effort, exact, m5_gate, outcome, paper_short,
                            relative_volume, study_session)
_BACKTEST_PATH = ROOT / "tools" / "ny_box_backtest_v4.py"
_BACKTEST_SPEC = importlib.util.spec_from_file_location("ny_box_backtest_v4_local", _BACKTEST_PATH)
_BACKTEST_MODULE = importlib.util.module_from_spec(_BACKTEST_SPEC)
_BACKTEST_SPEC.loader.exec_module(_BACKTEST_MODULE)
export_inputs, ny_open, support = (
    _BACKTEST_MODULE.export_inputs, _BACKTEST_MODULE.ny_open, _BACKTEST_MODULE.support
)

DAY = date(2026, 11, 24)
OPEN = int(ny_open(DAY).timestamp()) + 7200
A = OPEN + 2 * M15
L = A + M15
END = (OPEN//86400+1)*86400


def bar(t, o=1.5706, h=1.5709, l=1.5704, c=1.5706, vol=10):
    return Bar(t, o, h, l, c, vol)


def fixture():
    m15 = {t:bar(t) for t in range(OPEN-6*3600, END, M15)}
    m15[OPEN] = bar(OPEN, h=1.571, l=1.570)
    m15[OPEN+M15] = bar(OPEN+M15, h=1.57104)
    m15[A] = bar(A, l=1.57030, c=1.57035)  # A+15 only, earlier endpoint differs
    m5 = {t:bar(t) for t in range(OPEN-6*3600, END, M5)}
    m5[A-3*M5] = bar(A-3*M5,l=1.5703)  # confirmed exactly at A
    return m15, m5


def writable_tempdir():
    """Use inherited Windows ACLs instead of TemporaryDirectory's owner-only mode."""
    path = Path(tempfile.gettempdir()) / ("ict3-nybox-" + uuid.uuid4().hex)
    os.mkdir(path, 0o777)
    try:
        return path
    except BaseException:
        shutil.rmtree(path, ignore_errors=True)
        raise


class V4CoreTest(unittest.TestCase):
    def test_filter_causally_includes_a_plus_5_and_l(self):
        _,m5 = fixture()
        m5[A] = bar(A, l=1.5701,c=1.5702)
        self.assertEqual(m5_gate(m5,A,L), ("FIRE", A+M5))
        m5[A] = bar(A)
        m5[L-M5] = bar(L-M5, l=1.5701,c=1.5702)
        self.assertEqual(m5_gate(m5,A,L), ("FIRE", L))

    def test_filter_keeps_l_plus_5_out_and_gaps_separate(self):
        _,m5 = fixture()
        m5[L] = bar(L,l=1.5701,c=1.5702)
        self.assertEqual(m5_gate(m5,A,L), ("NO_FIRE", None))
        del m5[A+M5]
        self.assertEqual(m5_gate(m5,A,L), ("UNAVAILABLE_WINDOW", None))

    def test_label_uses_first_close_and_not_fifth(self):
        m15,_ = fixture()
        self.assertEqual(outcome(m15,A,END,1.571,1.5705),"REJECTION")
        self.assertEqual(outcome(m15,L,END,1.571,1.5705),"LATERAL")
        m15[L] = bar(L,l=1.5702,c=1.5703)
        self.assertEqual(outcome(m15,L,END,1.571,1.5705),"REJECTION")
        m15[L] = bar(L)
        m15[L+60*60]=bar(L+60*60,l=1.5702,c=1.5703)
        self.assertEqual(outcome(m15,L,END,1.571,1.5705),"LATERAL")
        del m15[L+M15]
        self.assertEqual(outcome(m15,L,END,1.571,1.5705),"CENSORED_M15_GAP")

    def test_relative_and_effort_only_use_closed_contiguous_input(self):
        m15,m5 = fixture()
        touch=m15[OPEN+M15]._replace(vol=30)
        self.assertEqual(relative_volume(m15,touch),3)
        del m15[OPEN-2*M15]
        self.assertIsNone(relative_volume(m15,touch))
        before=effort(m5,L)
        m5[L]=bar(L,l=1.57059,h=1.57061,vol=100000000)
        self.assertIs(effort(m5,L), before)
        self.assertIsNotNone(exact(m5,L-20*M5,L,M5))
        del m5[L-M5]
        self.assertIsNone(effort(m5,L))

    def test_execution_veto_close_ambiguity_and_censor(self):
        _,m5 = fixture()
        end_bar=L+55*60
        m5[end_bar]=bar(end_bar,c=1.57041)
        r=paper_short(m5,A,L,END,1.571)
        self.assertEqual((r["status"],r["exit"]),("TIME_CLOSE",1.57041))
        self.assertAlmostEqual(r["gross_r"],19/41)
        m5[L-M5]=bar(L-M5,h=1.57101)
        self.assertEqual(paper_short(m5,A,L,END,1.571)["status"],"VETO_PRE_ENTRY_STOP")
        m5[L-M5]=bar(L-M5)
        m5[L+M5]=bar(L+M5,h=1.57101,l=1.5697)
        self.assertEqual(paper_short(m5,A,L,END,1.571)["status"],"AMBIGUOUS_STOP")
        del m5[L+M5]
        self.assertEqual(paper_short(m5,A,L,END,1.571)["status"],"CENSORED_M5_GAP")
        del m5[L]
        self.assertEqual(paper_short(m5,A,L,END,1.571)["status"],"VETO_MISSING_ENTRY_OPEN")

    def test_paper_admission_does_not_use_label_or_its_future_gap(self):
        m15,m5=fixture()
        r,_=study_session(m15,m5,OPEN,END)
        self.assertEqual(r["outcome_l"],"LATERAL")
        for opens in (L,L+M15):
            m15[opens] = bar(opens,h=1.57125,c=1.5712)
        s,_=study_session(m15,m5,OPEN,END)
        self.assertEqual(s["outcome_l"],"BREAK")
        del m15[L+M15]
        t,_=study_session(m15,m5,OPEN,END)
        self.assertNotEqual(t["outcome_l"],s["outcome_l"])
        for key in ("gate","paper_entered","paper_entry","paper_gross_r"):
            self.assertEqual({r[key],s[key],t[key]},{r[key]})

    def test_first_touch_must_be_latest_after_gap_and_outcomes_end_at_midnight(self):
        m15,m5=fixture()
        del m15[OPEN+M15]
        self.assertEqual(study_session(m15,m5,OPEN,END)[1],"M15_GAP_BEFORE_FIRST_TOUCH")
        self.assertEqual(outcome(m15,END-M15,END,1.571,1.5705),"CENSORED_SESSION_END")

    def test_cli_reads_hash_locked_synthetic_archive_and_rejects_tamper(self):
        m15,m5=fixture()
        m5[L]=bar(L,l=1.5701,c=1.5702)
        born, until=support(DAY,DAY)
        metadata=dict(symbol="EURCAD", broker_cutoff=END, dated_offset_evidence={
            str(DAY): {"seconds":7200}},
            query_bounds_encoded_as_utc=[born.isoformat(),until.isoformat()])
        base=writable_tempdir()
        try:
            archive=base/"input"
            archive.mkdir()
            export_inputs(archive, {tf:[(*b,12,0) for b in rs.values()]
                                    for tf,rs in (("M5",m5),("M15",m15))},metadata)
            prefix=[sys.executable,"-B","-X","utf8",str(ROOT/"tools/ny_box_backtest_v4.py"),
                    "--start",str(DAY),"--end",str(DAY),"--inputs",str(archive/"inputs.json")]
            out=base/"out"
            result=subprocess.run(prefix+["--out",str(out)],check=True,capture_output=True,text=True,
                                  encoding="utf-8")
            self.assertIn("OBSERVE_ONLY_NO_ORDER",result.stdout)
            data=json.loads((out/"report.json").read_text(encoding="utf-8"))
            self.assertFalse(data["entry_authorized"])
            t=data["tracks"]["verified"]
            self.assertEqual(t["standalone_a"]["counts"]["REJECTION"],1)
            self.assertEqual(t["m5"]["no_fire"]["counts"]["LATERAL"],1)
            self.assertEqual(t["paper"]["baseline"]["opportunities_at_l"],1)
            with (out/"sessions.csv").open(newline="",encoding="utf-8") as f:
                row=next(csv.DictReader(f))
            self.assertEqual((row["gate"],row["outcome_a"],row["outcome_l"]),
                             ("NO_FIRE","REJECTION","LATERAL"))
            raw=archive/"eurcad_m5_raw.csv.gz"
            raw.write_bytes(raw.read_bytes()+b"x")
            bad=subprocess.run(prefix+["--out",str(base/"nope")],capture_output=True,text=True,
                               encoding="utf-8")
            self.assertNotEqual(bad.returncode,0)
            self.assertIn("compressed input hash mismatch",bad.stderr)
            self.assertFalse((base/"nope").exists())
        finally:
            shutil.rmtree(base, ignore_errors=True)


if __name__=="__main__":
    unittest.main()
