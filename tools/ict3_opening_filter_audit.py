"""Separate price-context experiment on independently aligned EURUSD sessions."""
from datetime import datetime,date,time
from zoneinfo import ZoneInfo
from pathlib import Path
import json
from eurusd_stoch_london_ny import ROOT, raw, outcome, rate, STEP
W=ROOT/'reports'/'ict3_opening_filter_audit'
S=ROOT/'reports'/'eurusd_stoch_london_ny_clock_audit'/'replay_with_h1_alignment.json'
HOLD='2025-07-01'

def retest_state(bars,edge,side):
    if any((b[4]-edge)*side<=0 for b in bars):return 'LOST'
    if any(b[3]<=edge<=b[2] for b in bars):return 'RETEST_HELD'
    return 'NO_TOUCH_HELD'

def evaluate(r,m):
    day=date.fromisoformat(r['date'])
    n=int(datetime.combine(day,time(8),ZoneInfo('America/New_York')).timestamp())+r['offset']
    close_t=n+STEP
    cut=n+6*STEP
    expected=r['side'] if r['family']=='BREAK' else -r['side']
    box=r['pre_NY_london_range']; edge=box[expected==1]
    if not all(t in m for t in range(n,cut,STEP)) or r['noon_result']=='MISSING':return None
    state=outcome(m[n][4],box,expected)
    retest=retest_state([m[t] for t in range(close_t,cut,STEP)],edge,expected) if state=='CONFIRMS' else 'NOT_APPLICABLE'
    return dict(date=r['date'],family=r['family'],side=r['side'],stoch=r['context'],edge=edge,
      first_close=m[n][4],first_m15=state,retest=retest,noon=r['ny_12']['close'],noon_result=r['noon_result'])

def main():
    assert retest_state([(0,9,12,9,11)],10,1)=='RETEST_HELD'
    assert retest_state([(0,9,12,9,10)],10,1)=='LOST'
    assert retest_state([(0,11,12,11,11)],10,1)=='NO_TOUCH_HELD'
    W.mkdir(parents=True,exist_ok=True)
    (W/'opening_protocol.json').write_text(json.dumps(dict(
      rules='Use same clock-aligned days and frozen London pattern, families pooled for headline and separate as diagnostic. NY opening close at 08:15 ET, before a fixed 09:30 ET retest observation cutoff. Retest of correct external range edge includes a touch and strictly beyond close with no closing loss through 09:30. Compare final NY 12:00 close outside London box expected side; no entry/P&L. No thresholds tuned.',
      temporal_cut=HOLD),indent=2),encoding='utf8')
    m=raw()['M15']
    rows=[evaluate(r,m) for r in json.loads(S.read_text(encoding='utf8')) if r.get('family') and r.get('context') is not None]
    rows=[r for r in rows if r is not None]
    slices={}
    for part,check in [('all',lambda r:True),('earlier',lambda r:r['date']<HOLD),('later',lambda r:r['date']>=HOLD)]:
      for family in ('ALL','SWEEP','FAILED_BREAK','BREAK'):
        z=[r for r in rows if check(r) and (family=='ALL' or r['family']==family)]
        slices[f'{part}/{family}']={key:rate([r for r in z if f(r)]) for key,f in [
          ('baseline',lambda r:True),('ny_first_m15_expected',lambda r:r['first_m15']=='CONFIRMS'),
          ('ny_first_m15_other',lambda r:r['first_m15']!='CONFIRMS'),
          ('retest_held',lambda r:r['retest']=='RETEST_HELD'),
          ('no_touch_held',lambda r:r['retest']=='NO_TOUCH_HELD'),('lost',lambda r:r['retest']=='LOST')]}
    (W/'opening_cases.json').write_text(json.dumps(rows,indent=1),encoding='utf8')
    (W/'opening_summary.json').write_text(json.dumps(slices,indent=2),encoding='utf8')
    for name,g in slices.items(): print(name,' '.join(f'{key}:{v.get("y",0)}/{v["n"]}' for key,v in g.items()))
    print('same cases',*[r for r in rows if r['date'] in ('2025-01-15','2025-02-12')])
if __name__=='__main__':main()

