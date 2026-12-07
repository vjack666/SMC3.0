"""Comparative research for EURCAD and EURUSD, no trading/production changes."""
import json
from pathlib import Path
from datetime import datetime,timezone,date
from bisect import bisect_left
from collections import Counter
from statistics import mean
from eurusd_stoch_london_ny import ROOT,START,STEP,stamp,stoch,rate,bar_event
from sesiones import opening_schedule
from diario import mt5,connection,config

OUT=ROOT/'reports'/'ict3_m15_eurcad_eurusd'
E=ROOT/'reports'/'eurusd_stoch_london_ny_clock_audit'/'clock_by_date.json'
SPLIT='2025-07-01'
END=date(2026,1,1)
RULES=dict(sample='EURCAD and EURUSD from same native MT5 server, dated shared clock jointly aligned using EURUSD H1 independent feed; 283 dates through 2025-12-31, no propagation to 2026',
 event='First PDH/PDL break or wick sweep in each separate opening hour 08:00-09:00 local (London/NY ICT); simultaneous two-sided = exclude. Day prior PDH/PDL from broker D1. Break direction in direction of close; sweep in opposite direction. Time-zero is M15 close, no trade.',
 outcome='Fixed observation at +45 minutes from trigger; test 2 hours after observation, all M15 contiguity required. Confirms iff final close breaks the event-candle extreme in expected direction; contrary beyond opposite extreme; otherwise inside. Same endpoints for every label.',
 filters=dict(two_close='BREAK only, next M15 also outside PDH/PDL',retet='M15 touches broken/swept daily level from the expected side and closes on that side; no wrong-side M15 close before observation cutoff',
 m5_structure='Diagnostic proxy: last two-wing M5 pivot already confirmed at trigger, later M5 close beyond in expected direction. Not whole ICT3-CONT-v1.',
 m15_fvg='Diagnostic FVG directional, contiguous 3 closed M15 candles, formed after trigger open and still active at observation; invalidated by close beyond far side.',
 h4_fvg='Diagnostic: active directional H4 FVG as of trigger, intersects event candle range; same geometry; no OB proxy.',
 d1_direction='Previous closed daily candle body aligns with expected direction.',
 stoch='Same H/L 14,3,3 as app. At observation, K on expected half of range and up/down >=5 points over previous 3 closed M15.',
 tick_vol='Trigger tick volume >= mean of 20 prior M15, positive and contiguous. Activity only, not market-wide volume.'),
 constraints='Complete-case same denominator within filter, unknown separately. No trade, spread, costs, gains, losses, stop/TP or changes in production. Observational association, not a signal.')

def read(symbol):
    v={}
    for tf in ('D1','H4','M15','M5'):
        p={}
        start=stamp(START)-86400*20
        stop=stamp(END)
        while start<stop:
            nxt=min(stop,start+86400*75)
            rows=mt5.copy_rates_range(symbol,getattr(mt5,'TIMEFRAME_'+tf),
              datetime.fromtimestamp(start,timezone.utc),datetime.fromtimestamp(nxt-1,timezone.utc))
            if rows is None or not len(rows):raise RuntimeError((symbol,tf,start,mt5.last_error()))
            for r in rows:
                t=int(r['time'])
                z=(t,*(float(r[f]) for f in ('open','high','low','close')),int(r['tick_volume']))
                assert z[3]<=min(z[1],z[4])<=max(z[1],z[4])<=z[2]
                if t in p: assert p[t]==z
                p[t]=z
            start=nxt
        v[tf]=dict(sorted(p.items()))
    return v

def span(b,a,z,s):
    w=[b.get(t) for t in range(a,z,s)]
    return None if any(r is None for r in w) else w

def gap(a,b,c,direction,s):
    if b[0]-a[0]!=s or c[0]-b[0]!=s:return None
    if direction==1 and c[3]>a[2]:return a[2],c[3]
    if direction==-1 and c[2]<a[3]:return c[2],a[3]

def active_gap(bars,direction,s,intersect=None,earliest=None):
    for i in range(2,len(bars)):
        if earliest is not None and bars[i][0]<earliest:continue
        z=gap(*bars[i-2:i+1],direction,s)
        if not z:continue
        lo,hi=z
        if intersect and (lo>intersect[1] or hi<intersect[0]):continue
        if not any(b[4]<lo if direction==1 else b[4]>hi for b in bars[i+1:]):return True
    return False

def trace_m5(b,t0,cut,direction):
    past=span(b,t0-300*24,t0,300); future=span(b,t0,cut,300)
    if past is None or future is None:return None
    idx=2 if direction==1 else 3
    peaks=[r[idx] for i,r in enumerate(past) if 2<=i<len(past)-2 and
      all((r[idx]-past[j][idx])*direction>0 for j in (i-2,i-1,i+1,i+2))]
    return None if not peaks else any((r[4]-peaks[-1])*direction>0 for r in future)

def scan(b,clock):
    m,h5,h4,d=b['M15'],b['M5'],b['H4'],b['D1']; days=list(d)
    osc=stoch([x[:5] for x in m.values()])
    ht=list(h4)
    counts=Counter()
    cases=[]
    for d0,off in clock.items():
      day=date.fromisoformat(d0); j=bisect_left(days,stamp(day))
      if j==0 or j>=len(days) or days[j]!=stamp(day):counts['MISSING_D1']+=2;continue
      y=d[days[j-1]]
      for name,_,_,opening in opening_schedule(day):
        start=int(opening.timestamp())+off
        w=span(m,start-STEP,start+4*STEP,STEP)
        if not w:counts['MISSING_OPEN']+=1;continue
        trigger=None; ambiguous=False
        for p,r in zip(w,w[1:]):
          hits=[(direction,level,bar_event(r,p,level,direction)) for direction,level in ((1,y[2]),(-1,y[3]))]
          hits=[q for q in hits if q[2] in ('BREAK','SWEEP')]
          if len(hits)>1:ambiguous=True;break
          if hits:trigger=(r,*hits[0]);break
        if ambiguous:counts['AMBIGUOUS']+=1;continue
        if not trigger:counts['NO_EVENT']+=1;continue
        tr,side,level,family=trigger
        expected=side if family=='BREAK' else -side
        t0=tr[0]+STEP; cut=t0+3*STEP; end=cut+8*STEP
        seq=span(m,t0,end,STEP)
        if seq is None:counts['MISSING_FOLLOWUP']+=1;continue
        obs=seq[:3]; final=seq[-1][4]
        hit=(final-tr[2])*expected>0 if expected==1 else final<tr[3]
        contrary=final<tr[3] if expected==1 else final>tr[2]
        target='CONFIRMS' if hit else 'CONTRARY' if contrary else 'INSIDE'
        # All qualifiers are evaluated at the same fixed landmark, prior to outcome.
        retest=not any((r[4]-level)*expected<=0 for r in obs) and any(r[3]<=level<=r[2] for r in obs)
        hh=bisect_left(ht,t0-14400+1)
        hr=[h4[t] for t in ht[max(0,hh-45):hh]]
        hist=span(m,tr[0]-20*STEP,tr[0],STEP)
        k0=osc[cut-STEP][0]; k1=osc[cut-4*STEP][0]
        qualifiers=dict(two_close=(obs[0][4]-level)*expected>0 if family=='BREAK' else None,
          retest=retest,m5_structure=trace_m5(h5,t0,cut,expected),
          m15_fvg=active_gap([x for x in w if x[0]<tr[0]][-2:]+[tr,*obs],expected,STEP,earliest=tr[0]),
          h4_fvg=active_gap(hr,expected,14400,intersect=(tr[3],tr[2])) if len(hr)>=3 else None,
          d1_direction=(y[4]-y[1])*expected>0,
          stoch=(k0-50)*expected>=0 and (k0-k1)*expected>=5 if None not in (k0,k1) else None,
          tick_vol=tr[5]>=mean(r[5] for r in hist) if hist and tr[5]>0 and min(r[5] for r in hist)>0 else None)
        current=span(m,stamp(day),cut,STEP)
        cases.append(dict(date=d0,session=name,family=family,side=side,pdh=y[2],pdl=y[3],
          day_range_at_cut=[min(r[3] for r in current),max(r[2] for r in current)] if current else None,
          offset=off,session_open_m15=w[1][:5],event_m15=tr[:5],known=t0,cut=cut,end=end,noon_result=target,
          outcome_close=final,qualifiers=qualifiers))
        counts['ELIGIBLE']+=1
    return cases,counts

def main():
    assert gap((0,2,3,1,2),(900,3,4,2,3),(1800,5,6,4,5),1,900)==(3,4)
    assert not active_gap([(0,2,3,1,2),(900,3,4,2,3),(1800,5,6,4,5),(2700,4,5,2,2)],1,900)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'protocol.json').write_text(json.dumps(RULES,indent=2),encoding='utf8')
    clock={r['date']:r['best'] for r in json.loads(E.read_text(encoding='utf8')) if r['status']=='ALIGNED_H1'}
    for s in ('EURCAD','EURUSD'):
      with connection(config()): b=read(s)
      rows,coverage=scan(b,clock)
      assert sum(coverage.values())==len(clock)*2
      cuts={}
      for part in ('earlier','later','all'):
        for session in ('ALL','Londres','Nueva York'):
         for kind in ('ALL','BREAK','SWEEP'):
          z=[r for r in rows if (part=='all' or (part=='later')==(r['date']>=SPLIT)) and
             (session=='ALL' or r['session']==session) and (kind=='ALL' or r['family']==kind)]
          cuts['/'.join((part,session,kind))]=dict(baseline=rate(z),filters={
             k:{'yes':rate([r for r in z if r['qualifiers'][k] is True]),
                'no':rate([r for r in z if r['qualifiers'][k] is False]),
                'unknown':sum(r['qualifiers'][k] is None for r in z)}
             for k in rows[0]['qualifiers']})
      (OUT/(s+'_cases.json')).write_text(json.dumps(rows,indent=1),encoding='utf8')
      (OUT/(s+'_summary.json')).write_text(json.dumps(dict(coverage=coverage,cuts=cuts),indent=1),encoding='utf8')
      print(s,coverage,flush=True)
      for name in ('earlier/ALL/ALL','later/ALL/ALL','all/ALL/ALL','all/ALL/BREAK','all/ALL/SWEEP'):
       u=cuts[name]; print(name,u['baseline'],{k:([x.get('y',0),x['n']],[y.get('y',0),y['n']],v['unknown'])
         for k,v in u['filters'].items() for x,y in [(v['yes'],v['no'])]},flush=True)
if __name__=='__main__':main()

