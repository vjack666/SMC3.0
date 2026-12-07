"""EURCAD v5 second-pass audit. Research only; no execution or server writes."""
import argparse,bisect,csv,hashlib,json,sys
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
import MetaTrader5 as mt5
import pandas as pd
from v5_revision_core import H4,active_at,contact_bar,fvg_from_three
from v5_phase1_revision import d1_references,wilson,difference

M15=900
D1=86400
# Raw broker clock. 18:00 Ecuador = 01:00 next day MT5 on this verified date.
CUTOFF=1795568400
PRICES=('open','high','low','close')
EPS=0.0000001
SOURCE=ROOT/'reports/v5_phase1_revision'
OUT=ROOT/'reports/v5_phase2_intrabar'

def prices(o,h,l,c):
    return dict(zip(PRICES,(o,h,l,c)))

def read_native(tf, span):
    result=mt5.copy_rates_range('EURCAD',tf,datetime(2024,1,1,tzinfo=timezone.utc),
                                datetime.fromtimestamp(CUTOFF,tz=timezone.utc))
    if result is None or not len(result):
        raise RuntimeError((tf, mt5.last_error()))
    out={}
    for row in result:
        t=int(row['time'])
        if t+span<=CUTOFF:
            x={'time':t, **prices(*(float(row[k]) for k in PRICES))}
            if t in out and out[t]!=x: raise ValueError(f'conflicting duplicate {tf} {t}')
            out[t]=x
    return out

def reconcile(row,m15):
    t=row['time']
    part=[m15.get(t+i*M15) for i in range(16)]
    if any(x is None for x in part): return None,'MISSING_M15'
    agg=prices(part[0]['open'],max(x['high'] for x in part),
               min(x['low'] for x in part),part[-1]['close'])
    if any(abs(row[k]-agg[k])>EPS for k in PRICES):
        return None,'OHLC_MISMATCH'
    return part,'OK'

def ordered(part,a,b):
    # If both thresholds hit first in one M15 candle, do not infer tick order.
    first=[]
    for op,level in (a,b):
        found=next((i for i,x in enumerate(part) if
                    (x['high']>=level-EPS if op=='up' else x['low']<=level+EPS)),None)
        first.append(found)
    if None in first:return 'THRESHOLD_MISSING'
    if first[0]==first[1]:return 'SAME_M15'
    return 'A_THEN_B' if first[0]<first[1] else 'B_THEN_A'

def close_outcome(after,z):
    lo,hi,side=z['low'],z['high'],z['direction']
    c=[x['close'] for x in after]
    if side==1:
        if min(c)<lo:return 'INVALIDATION'
        if min(c)<(lo+hi)/2:return 'DEEPER_PENETRATION'
        if max(c)>=hi+(hi-lo)/2:return 'REJECTION'
    else:
        if max(c)>hi:return 'INVALIDATION'
        if max(c)>(lo+hi)/2:return 'DEEPER_PENETRATION'
        if min(c)<=lo-(hi-lo)/2:return 'REJECTION'
    return 'UNRESOLVED'

def assess(z,contact,h4,m15):
    t=contact['time']; after=[h4.get(t+i*H4) for i in (1,2,3)]
    bull=z['direction']==1
    lo,hi=z['low'],z['high']
    checks=[]; states=[]
    if contact['low']<lo and contact['high']>hi:
        checks.append(('CONTACT',contact,('up',hi),('down',lo)))
    away=hi+(hi-lo)/2 if bull else lo-(hi-lo)/2
    for bar in [x for x in after if x]:
        if (bar['low']<lo and bar['high']>=away) if bull else (bar['high']>hi and bar['low']<=away):
            checks.append(('FOLLOWUP',bar,('up',away),('down',lo)) if bull else
                          ('FOLLOWUP',bar,('down',away),('up',hi)))
    for phase,bar,a,b in checks:
        seq,status=reconcile(bar,m15)
        states.append(phase+':'+(ordered(seq,a,b) if seq else status))
    if any(x is None for x in after): return 'INCOMPLETE','|'.join(states)
    if any(not s.endswith(('A_THEN_B','B_THEN_A')) for s in states):
        return 'AMBIGUOUS','|'.join(states)
    return close_outcome(after,z),'|'.join(states)

def summarize(rows,field):
    groups=[]
    for flag in (True,False):
        subset=[r for r in rows if r[field]==flag]
        usable=[r for r in subset if r['new'] not in {'AMBIGUOUS','INCOMPLETE','NO_FIRST_CONTACT','INPUT_MISMATCH'}]
        k=sum(r['new']=='REJECTION' for r in usable)
        n=len(usable)
        partial=sum(r['new'] in {'AMBIGUOUS','INCOMPLETE','INPUT_MISMATCH'} for r in subset)
        eligible=n+partial
        groups.append(dict(active=flag,total=len(subset),n=n,k=k,p=k/n if n else None,ci95=wilson(k,n),
                           pessimistic=k/eligible if eligible else None,optimistic=(k+partial)/eligible if eligible else None,
                           outcomes=dict(Counter(r['new'] for r in subset))))
    return dict(groups=groups,difference=difference(*groups))

def checks():
    z={'low':1.,'high':1.1,'direction':1}
    q=[prices(1.16,1.17,1.15,1.16),prices(1.15,1.16,.99,1.02)]
    assert ordered(q,('up',1.1),('down',1.))=='A_THEN_B'
    assert ordered([q[-1]],('up',1.1),('down',1.))=='SAME_M15'
    assert close_outcome([{'close':1.16},{'close':1.02},{'close':1.17}],z)=='DEEPER_PENETRATION'
    assert reconcile({'time':0}, {})[1]=='MISSING_M15'
    assert assess(z,{'time':0,'low':1.02,'high':1.15}, {}, {})[0]=='INCOMPLETE'
    part={i*M15:{'time':i*M15,**prices(1.12,1.17,1.02,1.13)} for i in range(16)}
    assert reconcile({'time':0,**prices(1.12,1.17,1.02,1.13)},part)[1]=='OK'
    assert reconcile({'time':0,**prices(1.12,1.18,1.02,1.13)},part)[1]=='OHLC_MISMATCH'
    assert close_outcome([{'close':1.05},{'close':1.16},{'close':.98}],z)=='INVALIDATION'

def main():
    checks()
    if '--tests' in sys.argv:
        print('8 fixture assertions OK');return
    if not mt5.initialize(): raise RuntimeError(mt5.last_error())
    try:
        d,h,m=[read_native(tf,p) for tf,p in [(mt5.TIMEFRAME_D1,D1),(mt5.TIMEFRAME_H4,H4),(mt5.TIMEFRAME_M15,M15)]]
    finally: mt5.shutdown()
    native=list(h.values()); hts=list(h)
    dz,_=d1_references(pd.DataFrame(d.values()))
    dc=[(t+D1,x['close']) for t,x in d.items()]
    inputs=list(csv.DictReader((SOURCE/'visits.csv').open(encoding='utf-8')))
    zs={r['id']:r for r in csv.DictReader((SOURCE/'zones.csv').open(encoding='utf-8'))}
    saved={r['id']:r for r in inputs}
    rows=[]
    for zid,raw in zs.items():
        r=saved.get(zid,{})
        know=int(raw['confirm']); i=bisect.bisect_left(hts,know)-1
        z=fvg_from_three(native,i) if i>=2 else None
        out=dict(id=zid,low=raw['low'],high=raw['high'],confirm=know,old=r.get('outcome','NO_FIRST_CONTACT'),
                 legacy_active=r.get('active_overlap')=='True',causal_active=None,contact=None,states='')
        if not z or z['id']!=zid or abs(z['low']-float(raw['low']))>EPS or abs(z['high']-float(raw['high']))>EPS:
            out['new']='INPUT_MISMATCH'
        else:
            c=contact_bar(native[i+1:],z)
            if not c: out['new']='NO_FIRST_CONTACT'
            else:
                t=c['time'];out['contact']=t
                if r and int(r['contact'])!=t: out['new']='INPUT_MISMATCH'
                else: out['new'],out['states']=assess(z,c,h,m)
                active=[zz['id'] for zz in dz if zz['low']<=z['high'] and zz['high']>=z['low']
                        and zz['knowable']<=t and active_at(zz,t,[(a,b) for a,b in dc if a>=zz['knowable']])]
                out['causal_active']=bool(active);out['causal_ids']='|'.join(active)
        rows.append(out)
    first=[r for r in rows if r['contact'] is not None]
    later=int(datetime(2025,7,1,tzinfo=timezone.utc).timestamp())
    hm=Counter(reconcile(b,m)[1] for b in h.values())
    def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
    baseline=[dict(r,new=r['old']) for r in first]
    report=dict(cutoff=CUTOFF,mode='OBSERVE_ONLY_NO_ORDER',case_scope='archived v5 zones matched to fixed closed native bars',
        rules='Reconcile 16 native closed M15 to H4 OHLC, order only across distinct sub-bars; frozen H4 close precedence and complete 3-bar horizon unchanged. Resolving two levels inside an M15 remains unavailable.',
        bars={name:dict(n=len(x),first=min(x),last=max(x),sha256_normalized=hashlib.sha256(json.dumps(x,separators=(',',':')).encode()).hexdigest()) for name,x in [('D1',d),('H4',h),('M15',m)]},
        inputs={f.name:sha(f) for f in [SOURCE/'visits.csv',SOURCE/'zones.csv']},script_sha256=sha(Path(__file__)),
        reconciliation=dict(hm),n=len(rows),archived_contact=len(inputs),closed_contact=len(first),
        transitions=dict(Counter(f"{r['old']} => {r['new']}" for r in rows)),
        unresolved_details=dict(Counter(s for r in rows if r['new']=='AMBIGUOUS' for s in r['states'].split('|') if not s.endswith(('A_THEN_B','B_THEN_A')))),
        old_ambiguous_or_incomplete_resolved=int(sum(r['old'] in {'AMBIGUOUS','INCOMPLETE'} and r['new'] in {'REJECTION','INVALIDATION','DEEPER_PENETRATION','UNRESOLVED'} for r in rows)),
        legacy_before=summarize(baseline,'legacy_active'),legacy_after=summarize(first,'legacy_active'),
        causal_after=summarize(first,'causal_active'),
        legacy_later=summarize([r for r in first if r['contact']>=later],'legacy_active'),
        causal_later=summarize([r for r in first if r['contact']>=later],'causal_active'),
        overlap_reassignments=dict(Counter(f"{r['legacy_active']} => {r['causal_active']}" for r in first)),
        london_ny={'status':'BLOCKED_FOR_HISTORICAL_VERIFIED_COMPARISON','documented_dates':['2026-11-23','2026-11-24'],
          'reason':'Two verified broker offsets do not support a comparison. Replay uses only candles closed before the decision; research protocol remains separate.'},
        limits='No clean holdout; nominal intervals omit dependence among zones; missingness is not random. Legacy groups preserve archive; causal sensitivity excludes D1 closes before confirmation and uses close timestamps. No intrabar confirmation below M15, volume, signals, orders, alerts or live changes.')
    OUT.mkdir(exist_ok=True)
    with (OUT/'replay.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader();writer.writerows(rows)
    (OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=True))
if __name__=='__main__': main()

