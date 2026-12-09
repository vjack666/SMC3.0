"""FVG continuity regressions, including the real dashboard adapter (offline OHLC)."""
import json
from pathlib import Path
import unittest

from ict import PROFILE, analyze_cached, ict3_payload
from ict3_link import ACCEPTED, ACCEPTANCE_LOST, EXPANSION, POI_INVALID, RETESTING, build_ict3_link
from test_ict3_link import BAR, CLOSE, accepted_break, engine_object, m15_frame

EVIDENCE = Path(__file__).resolve().parent / "evidence" / "nov27_closed_input.json"
EVENT = "evt_fecb38d3032593f8"
CUTOFFS = (1795793400, 1795794300, 1795795200, 1795797900)


class PrimaryContinuityTest(unittest.TestCase):
    def fixture(self, direction=1):
        raw = {
            0: (1.21, 1.22, 1.209, 1.217),
            1: (1.21, 1.22, 1.209, 1.217),
            2: (1.21, 1.22, 1.209, 1.217),
            3: (1.21, 1.22, 1.209, 1.217),
            4: (1.21, 1.22, 1.209, 1.217),
            5: (1.212, 1.22, 1.209, 1.215),
            6: (1.213, 1.221, 1.206, 1.207),
            7: (1.207, 1.212, 1.203, 1.204),
            8: (1.21, 1.22, 1.209, 1.217),
        }
        ref = 2.4
        if direction < 0:
            raw = {i: (ref-o,ref-l,ref-h,ref-c) for i,(o,h,l,c) in raw.items()}
        frame = m15_frame(9, raw)
        def bounds(a,b):
            return (a,b) if direction>0 else (round(ref-b,8),round(ref-a,8))
        zones = [
            engine_object("original-index", "FVG", direction, *bounds(1.205,1.210),3,2),
            engine_object("late-index", "FVG", direction, *bounds(1.208,1.211),4,3),
        ]
        return frame, accepted_break(direction=direction, level=1.20), zones

    def test_same_primary_and_independent_secondary_both_directions(self):
        for side in (1,-1):
            with self.subTest(side=side):
                frame,event,zones = self.fixture(side)
                cuts = [build_ict3_link(event,zones,frame,CLOSE(i)) for i in (3,4,5,6)]
                self.assertEqual(len({x["primary_poi"] for x in cuts}),1)
                self.assertEqual(len(cuts[0]["poi_candidates"]),1)
                zones4 = {z["role"]:z for z in cuts[1]["poi_candidates"]}
                self.assertIsNone(zones4["secondary"]["first_touch_at"])
                self.assertEqual(cuts[2]["retest_at"],CLOSE(4))
                rows = {z["role"]:z for z in cuts[-1]["poi_candidates"]}
                self.assertEqual(cuts[-1]["current_state"],RETESTING)
                self.assertEqual(rows["primary"]["lifecycle_state"],"TOUCHED")
                self.assertEqual(rows["secondary"]["lifecycle_state"],"INVALIDATED")
                self.assertEqual(rows["secondary"]["invalidated_at"],CLOSE(6))
                self.assertTrue(all(r["first_touch_at"] is not None for r in rows.values()))
                terminated = build_ict3_link(event,zones,frame,CLOSE(8))
                self.assertEqual(terminated["current_state"],POI_INVALID)
                self.assertEqual(terminated["primary_poi"],cuts[0]["primary_poi"])
                self.assertEqual(terminated["transition_history"][-1]["at"],CLOSE(7))

    def test_slide_refresh_and_missing_predecessor_are_distinct(self):
        frame,event,zones = self.fixture()
        a = build_ict3_link(event,zones,frame,CLOSE(6))
        # Mimics fresh canonical objects whose window-relative position was
        # decremented, not the same objects passed into the next request.
        recomputed = [
            engine_object("left-shifted-primary", "FVG",1,1.205,1.210,3,2),
            engine_object("left-shifted-secondary", "FVG",1,1.208,1.211,4,3)
        ]
        for z in recomputed:
            z.confirmation_bar -= 1
            z.meta["middle_bar"] -= 1
        b = build_ict3_link(event,recomputed,frame.iloc[1:],CLOSE(6))
        self.assertEqual(a["primary_poi"],b["primary_poi"])
        self.assertEqual(a["transition_history"],b["transition_history"])
        self.assertEqual(b["continuity_status"],"RECONSTRUCTED_FROM_CLOSED_HISTORY")
        weak = build_ict3_link(event,recomputed[1:],frame.iloc[2:],CLOSE(6))
        self.assertIsNone(weak["primary_poi"])
        self.assertEqual(weak["continuity_status"],"PRIMARY_HISTORY_UNAVAILABLE")
        payload = ict3_payload([event],recomputed[1:],frame.iloc[2:],CLOSE(6))
        self.assertIn("PRIMARY_POI_HISTORY_UNAVAILABLE",payload["events"][0]["pending_evidence"])
        self.assertFalse(payload["events"][0]["entry_authorized"])

    def test_attached_primary_loss_before_retest_cannot_reopen(self):
        frame, event, zones = self.fixture()
        frame.loc[4, "low"] = 1.198
        frame.loc[4, "close"] = 1.199
        cut = build_ict3_link(event, zones, frame, CLOSE(8))
        self.assertEqual(cut["current_state"],ACCEPTANCE_LOST)
        self.assertEqual(cut["primary_poi"],build_ict3_link(event,zones,frame,CLOSE(3))["primary_poi"])
        self.assertEqual(cut["transition_history"][-1]["at"],CLOSE(4))
        self.assertIsNone(cut["retest_at"])

    def test_unlinked_wait_preserves_preexisting_rule(self):
        frame = m15_frame(12,{i:(1.21,1.22,1.209,1.217) for i in range(12)})
        frame.loc[6, "low"]=1.197
        frame.loc[6, "close"]=1.199
        event = accepted_break()
        a = build_ict3_link(event,[],frame,CLOSE(6),observation_windows=(4,))
        b = build_ict3_link(event,[],frame,CLOSE(10),observation_windows=(4,))
        self.assertEqual(a["current_state"],ACCEPTED)
        self.assertEqual(b["current_state"],ACCEPTED)
        self.assertEqual(b["transition_history"],[])

    @unittest.skipUnless(EVIDENCE.exists(),"private MT5 OHLC archive not bundled with the patch")
    def test_actual_dashboard_read_path_nov27(self):
        rows=json.loads(EVIDENCE.read_text(encoding="utf8"))["EURUSD"]
        history=tuple((tf,tuple(tuple(b) for b in rows[tf])) for tf in PROFILE)
        events=[]
        for c in CUTOFFS:
            dashboard=analyze_cached(history,"M15",c,symbol="EURUSD",digits=5,tick=.00001)
            events.append(next(e for e in dashboard["ict3"]["events"] if e["event_id"]==EVENT))
        self.assertEqual(len({item["primary_poi"] for item in events}),1)
        self.assertTrue(all(e["entry_authorized"] is False for e in events))
        primary=events[0]["primary_poi"]
        self.assertEqual([e["current_state"] for e in events],[ACCEPTED,ACCEPTED,RETESTING,RETESTING])
        found=[{z["role"]:z for z in e["poi_candidates"] if z["association_reason"]} for e in events]
        self.assertEqual(set(found[0]),{"primary"})
        self.assertEqual((round(found[0]["primary"]["low"],5),round(found[0]["primary"]["high"],5)),(1.09520,1.09609))
        self.assertEqual((round(found[1]["secondary"]["low"],5),round(found[1]["secondary"]["high"],5)),(1.09477,1.09502))
        self.assertIsNone(found[1]["secondary"]["first_touch_at"])
        for role in ("primary","secondary"):
            self.assertEqual(found[2][role]["first_touch_at"],CUTOFFS[2])
        self.assertEqual(found[-1]["primary"]["zone_id"],primary)
        self.assertEqual(found[-1]["primary"]["lifecycle_state"],"TOUCHED")
        self.assertEqual(found[-1]["secondary"]["lifecycle_state"],"INVALIDATED")
        self.assertEqual(found[-1]["secondary"]["invalidated_at"],CUTOFFS[-1])


if __name__ == "__main__":
    unittest.main()
