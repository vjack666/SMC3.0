"""Offline London Trader ICT checklist replay for EUR/CAD. No orders or server calls."""
from __future__ import annotations
import argparse,bisect,csv,gzip,hashlib,json,sys
from collections import Counter
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
from zoneinfo import ZoneInfo
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from v5_phase2_intrabar import mt5,prices,PRICES,CUTOFF,M15,H4,D1
from v5_phase1_revision import d1_references,wilson
from v5_revision_core import fvg_from_three
from sesiones import opening_schedule,LONDON,NEW_YORK,classify
import pandas as pd

OUT=ROOT/'reports/london_trader_ict_eurcad'
TZEC=ZoneInfo('America/Guayaquil')
VERIFIED={date(2026,11,23):7200,date(2026,11,24):7200}
REF='https://help.fundednext.com/en/articles/8019672-what-is-fundednext-s-server-time'
def ts(d):return int(d.timestamp())

def native(frame,secs):
    x=mt5.copy_rates_range('EURCAD',frame,datetime(1995,1,1,tzinfo=timezone.utc),
                          datetime.fromtimestamp(CUTOFF,timezone.utc))
    if x is None or not len(x):raise RuntimeError((frame,mt5.last_error()))
    out={}
    for r in x:
        t=int(r['time'])
        if t+secs>CUTOFF:continue
        row={'time':t,**prices(*(float(r[k]) for k in PRICES))}
        if t in out and out[t]!=row:raise ValueError('conflicting bar '+str(t))
        out[t]=row
    if not out:raise ValueError('no closed bars')
    return dict(sorted(out.items()))

def raw_offset(day,mode):
    if day in VERIFIED:return VERIFIED[day]
    if mode=='VERIFIED':return None
    if mode=='FIXED_PLUS2':return 7200
    zone=NEW_YORK if mode=='US_DST' else LONDON
    return 10800 if datetime.combine(day,datetime.min.time(),zone).dst() else 7200

def at_range(m,a,b):
    return [m.get(t) for t in range(a,b,M15)]
def candle(b):return (b['time'],*(b[k] for k in PRICES))
def span(b):return min(x['low'] for x in b),max(x['high'] for x in b)
def pos(p,lo,hi):return 'ABOVE' if p>hi else 'BELOW' if p<lo else 'INSIDE'
def ref(b,prior,lo,hi,name,high,low):
    return classify(candle(b),prior['close'],hi,lo,name,high,low,digits=5)['event'] if b and prior else None
def gap_cross(p,b,z):
    lo,hi=z['low'],z['high']
    return (p>hi and b['high']<lo) or (p<lo and b['low']>hi)
def touch(b,z):return b['low']<=z['high'] and b['high']>=z['low']
def life(z,h,m,mts):
    """Features only become available at close. No future bar is queried by active()."""
    t=z['confirm']; side=z['direction']; lo,hi=z['low'],z['high']
    hspan=H4 if z['tf']=='H4' else D1
    dead=next((b['time']+hspan for b in h.values() if b['time']>=t and
              (b['close']<lo if side==1 else b['close']>hi)),None)
    start=bisect.bisect_left(mts,max(t,mts[0]))
    first=None; full=None; first_gap=None
    end=bisect.bisect_left(mts,dead) if dead is not None else len(mts)
    for i in range(start,end):
        u=mts[i];b=m[u]
        if i and mts[i-1]<u-M15 and gap_cross(m[mts[i-1]]['close'],b,z) and first_gap is None:
            first_gap=u+M15
        if touch(b,z):
            if first is None:first=u+M15
            if b['low']<=lo if side==1 else b['high']>=hi:
                full=u+M15;break
    return dict(z,first=first,full=full,dead=dead,first_gap=first_gap,pre_m15_history=t<mts[0])

def active(z,t):return z['confirm']<=t and (z['dead'] is None or z['dead']>t)
def state(z,t):
    if z['full'] is not None and z['full']<=t:return 'FULLY_TRAVERSED_NOT_CLOSED_THROUGH'
    if z['first_gap'] is not None and z['first_gap']<=t:return 'GAP_PAST_WITHOUT_PRINT'
    if z['first'] is not None and z['first']<=t:return 'TOUCHED'
    return 'NO_TOUCH_OBSERVED_LIMITED_HISTORY' if z['pre_m15_history'] else 'UNTOUCHED'
def closest(zones,dz,t,p):
    pool=[z for z in zones if active(z,t) and state(z,t) not in ('FULLY_TRAVERSED_NOT_CLOSED_THROUGH','GAP_PAST_WITHOUT_PRINT')]
    if not pool:return None
    z=min(pool,key=lambda z:(max(z['low']-p,p-z['high'],0),-z['confirm'],z['id']))
    return dict(id=z['id'],lo=z['low'],hi=z['high'],direction=z['direction'],confirmed=z['confirm'],
                state=state(z,t),d1_ids=[d['id'] for d in dz if active(d,t) and
                d['low']<=z['high'] and d['high']>=z['low']],
                first_touch_close=z['first'] if z['first'] is not None and z['first']<=t else None)
def zone_visit(z,bs,prev):
    if not z:return {'state':'NO_H4_ZONE'}
    lo,hi,s=z['lo'],z['hi'],z['direction']
    away=hi+(hi-lo)/2 if s==1 else lo-(hi-lo)/2
    mid=(lo+hi)/2
    i=None
    for k,b in enumerate(bs):
        if touch(b,dict(low=lo,high=hi)):
            i=k;break
        if gap_cross(prev,b,dict(low=lo,high=hi)):
            return {'state':'GAP_PAST_NO_TOUCH','event_close':b['time']+M15}
        prev=b['close']
    if i is None:return {'state':'NOT_REACHED'}
    b=bs[i];start=b['time']+M15
    first_ever=z['state']=='UNTOUCHED'
    pending=None
    for x in bs[i:]:
        proves_away=x['close']>=away if s==1 else x['close']<=away
        crosses_far=x['low']<lo if s==1 else x['high']>hi
        closes_far=x['close']<lo if s==1 else x['close']>hi
        if crosses_far and (x['high']>=away if s==1 else x['low']<=away):
            return {'state':'AMBIGUOUS_SAME_M15','touch_close':start,'first_ever_proven':first_ever}
        if closes_far or proves_away:
            pending=dict(state='CROSS_BY_M15_CLOSE' if closes_far else 'REJECTION_BY_M15_CLOSE',
                         touch_close=start,event_close=x['time']+M15,first_ever_proven=first_ever)
            break
    return pending or dict(state='DEEP_M15_CLOSE_NO_RESOLUTION' if any(
        (x['close']<mid if s==1 else x['close']>mid) for x in bs[i:]) else 'TOUCHED_NO_RESOLUTION',
        touch_close=start,first_ever_proven=first_ever)

def ny_result(rows,lo,hi):
    loc=[pos(x['close'],lo,hi) for x in rows]
    side=next((x for x in loc if x!='INSIDE'),None)
    if side is None:
        return dict(first=loc[0],end=loc[-1],transition='NO_CLOSE_OUTSIDE_FIRST_HOUR',first_break_index=None,retest='N/A')
    at=loc.index(side);end=loc[-1]
    level=hi if side=='ABOVE' else lo
    retest=next((i for i,b in enumerate(rows[at+1:],at+1) if b['low']<=level<=b['high']),None)
    return dict(first=loc[0],end=end,transition='HELD_AT_HOUR_CLOSE' if end==side else
                'RETURNED_INSIDE_AT_HOUR_CLOSE' if end=='INSIDE' else 'REVERSED_TO_OPPOSITE_SIDE',
                first_break_index=at,retest=('NONE_AFTER_BREAK' if retest is None else
                'HELD_ON_RETEST_CLOSE' if loc[retest]==side else 'FAILED_ON_RETEST_CLOSE'),
                retest_index=retest, side=side)

def check():
    a=dict(time=0,open=10,high=12,low=9,close=11)
    assert ny_result([a]*4,8,10)['transition']=='HELD_AT_HOUR_CLOSE'
    assert ny_result([a,dict(a,close=9.8)],8,10)['transition']=='RETURNED_INSIDE_AT_HOUR_CLOSE'
    assert ny_result([a,dict(a,close=7)],8,10)['transition']=='REVERSED_TO_OPPOSITE_SIDE'
    assert gap_cross(10,dict(a,high=3),dict(low=4,high=5))
    assert raw_offset(date(2026,3,16),'US_DST')==10800 and raw_offset(date(2026,3,16),'EU_DST')==7200
    assert raw_offset(date(2026,11,24),'VERIFIED')==7200 and raw_offset(date(2026,11,22),'VERIFIED') is None
    assert opening_schedule(date(2026,11,24))[1][-1].hour==13
    z={'confirm':1800,'dead':3600,'first':2700,'full':None,'first_gap':None,'pre_m15_history':False}
    assert not active(z,1799) and active(z,1800) and not active(z,3600)
    assert state(z,2699)=='UNTOUCHED' and state(z,2700)=='TOUCHED'

def run_day(day,mode,m,d,ht,dt,zones,dz):
    offset=raw_offset(day,mode); row=dict(date=day.isoformat(),mode=mode,offset=offset,clock_verified=day in VERIFIED)
    if offset is None:return dict(row,status='UNVERIFIED_BROKER_OFFSET')
    (ln,_,asia,lond),(_,_,_,ny)=opening_schedule(day)
    l,n,a=(ts(x)+offset for x in (lond,ny,asia))
    row.update(london_utc=lond.isoformat(),ny_utc=ny.isoformat(),london_ec=lond.astimezone(TZEC).isoformat(),
               ny_ec=ny.astimezone(TZEC).isoformat(),london_raw=l,ny_raw=n)
    london=at_range(m,l,n); new=at_range(m,n,n+3600); asia=at_range(m,a,l)
    missing=lambda x:sum(y is None for y in x)
    row.update(london_missing=missing(london),ny_missing=missing(new),asia_missing=missing(asia))
    ix=bisect.bisect_right(dt,l-D1)-1
    daily=d[dt[ix]] if ix>=0 else None
    if daily:row.update(pdh=daily['high'],pdl=daily['low'],daily_open=daily['time'])
    if l in m:
        row.update(london_opening_low=m[l]['low'],london_opening_high=m[l]['high'],london_opening_close=m[l]['close'])
        if daily:row['london_first_vs_daily']=ref(m[l],m.get(l-M15),daily['low'],daily['high'],'D1','PDH','PDL')
        if asia and not missing(asia):
            lo,hi=span(asia);row.update(asia_low=lo,asia_high=hi,
                london_first_vs_asia=ref(m[l],m.get(l-M15),lo,hi,'Asia','Asia high','Asia low'))
    if n in m:
        row.update(ny_opening_low=m[n]['low'],ny_opening_high=m[n]['high'],ny_opening_close=m[n]['close'])
        if daily:row['ny_first_vs_daily']=ref(m[n],m.get(n-M15),daily['low'],daily['high'],'D1','PDH','PDL')
    if l-M15 in m:
        z=closest(zones,dz,l,m[l-M15]['close']);row['h4_at_london']=z
        if not missing(london):row['london_visit']=zone_visit(z,london,m[l-M15]['close'])
    if n-M15 in m:row['h4_at_ny']=closest(zones,dz,n,m[n-M15]['close'])
    if not missing(london):
        low,high=span(london);row.update(london_frozen_low=low,london_frozen_high=high,london_last_close=london[-1]['close'])
        if n in m:row['ny_first_vs_london']=ref(m[n],london[-1],low,high,'Londres','London high','London low')
        if not missing(new):row.update(ny_hour_close=new[-1]['close'],ny_result=ny_result(new,low,high))
    return dict(row,status='COMPLETE' if daily and l-M15 in m and not(missing(london) or missing(new)) else
                'NO_BARS' if missing(london)==len(london) and missing(new)==len(new) else 'INCOMPLETE')

def summarize(rows):
    c=[r for r in rows if r['status']=='COMPLETE']; n=len(c)
    v=Counter((r.get('london_visit') or {}).get('state','NOT_RECORDED') for r in c)
    outcomes=Counter(r['ny_result']['transition'] for r in c)
    first=Counter(r['ny_result']['first'] for r in c)
    y=[r for r in c if r['ny_result']['first']!='INSIDE']
    k=sum(r['ny_result']['first']==r['ny_result']['end'] for r in y)
    groups={}
    for key in ('REJECTION_BY_M15_CLOSE','CROSS_BY_M15_CLOSE','NOT_REACHED','AMBIGUOUS_SAME_M15'):
        g=[r for r in c if (r.get('london_visit') or {}).get('state')==key]
        groups[key]=dict(n=len(g),ny_first_hour=dict(Counter(r['ny_result']['transition'] for r in g)))
    return dict(n=n,status=dict(Counter(r['status'] for r in rows)),london_fvg_outcomes=dict(v),
        ny_first_close=dict(first),ny_first_hour=dict(outcomes),ny_first_outside_holds=dict(k=k,n=len(y),
        ci95=wilson(k,len(y))),ny_first_vs_london=dict(Counter((r.get('ny_first_vs_london') or {}).get('kind','NONE') for r in c)),
        ny_hour_by_london_visit=groups)

def main():
    check()
    if '--tests' in sys.argv:print('9 fixture checks OK');return
    if not mt5.initialize():raise RuntimeError(mt5.last_error())
    try:d,h,m=[native(tf,p) for tf,p in ((mt5.TIMEFRAME_D1,D1),(mt5.TIMEFRAME_H4,H4),(mt5.TIMEFRAME_M15,M15))]
    finally:mt5.shutdown()
    dts,hts,mts=map(list,(d,h,m)); hb=list(h.values())
    dz,_=d1_references(pd.DataFrame(d.values()))
    dz=[dict(z,confirm=z['knowable']) for z in dz]
    zones=[z for i in range(2,len(hb)) if (z:=fvg_from_three(hb,i))]
    zs=[life(z,h,m,mts) for z in zones]
    ds=[life(z,d,m,mts) for z in dz]
    first=datetime.fromtimestamp(mts[0],timezone.utc).date();last=datetime.fromtimestamp(CUTOFF,timezone.utc).date()
    days=[first+timedelta(days=i) for i in range((last-first).days+1)]
    days=[day for day in days if day.weekday()<5 and ts(opening_schedule(day)[1][-1])+10800<CUTOFF]
    modes=('VERIFIED','FIXED_PLUS2','US_DST','EU_DST')
    by_mode={mode:[run_day(day,mode,m,d,hts,dts,zs,ds) for day in days] for mode in modes}
    if not OUT.exists():OUT.mkdir()
    mfdir=ROOT/'reports/ict3_london/snapshots'
    evidence={}
    for day,off in VERIFIED.items():
        path=mfdir/day.isoformat()/'london_0815/freshness_report.json'
        f=path.read_bytes(); evidence[day.isoformat()]=dict(offset=off,path=str(path.relative_to(ROOT)),sha256=hashlib.sha256(f).hexdigest())
    manifest={}
    for label,x in [('D1',d),('H4',h),('M15',m)]:
        blob=json.dumps(x,separators=(',',':')).encode()
        (OUT/(label+'_closed.json.gz')).write_bytes(gzip.compress(blob,mtime=0))
        manifest[label]=dict(n=len(x),first_raw=min(x),last_raw=max(x),sha256=hashlib.sha256(blob).hexdigest())
    for mode,rr in by_mode.items():
        with (OUT/(mode.lower()+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rr for k in r)))
            w.writeheader();w.writerows({k:(json.dumps(v,separators=(',',':')) if isinstance(v,(dict,list)) else v)
                for k,v in r.items()} for r in rr)
    ps={mode:{r['date']:r for r in rr if r['status']=='COMPLETE'} for mode,rr in by_mode.items() if mode!='VERIFIED'}
    common=set.intersection(*(set(x) for x in ps.values()))
    diffs={}
    for left,right in [('US_DST','EU_DST'),('US_DST','FIXED_PLUS2'),('EU_DST','FIXED_PLUS2')]:
        diffs[left+' / '+right]=dict(n=len(common),offset_disagree=sum(ps[left][k]['offset']!=ps[right][k]['offset'] for k in common),
             first_hour_label_disagree=sum(ps[left][k]['ny_result']['transition']!=ps[right][k]['ny_result']['transition'] for k in common))
    agg=dict(cutoff=CUTOFF,mode='RESEARCH_ONLY',symbol='EURCAD',coverage=manifest,offset_evidence=evidence,
        clock_source=REF,clock_evidence_limit='FundedNext publishes seasonal offsets, not dated historical switches for the terminal. Independent EURCAD UTC feed attempt failed with HTTP 503. A clock scenario is not verification.',
        sessions=dict(rule='app-ict3.0 sesiones.opening_schedule: 08:00 Europe/London and 08:00 America/New_York; separate first M15; London range frozen strictly before NY',
          available_weekdays=len(days),first=days[0].isoformat(),last=days[-1].isoformat()),
        variants={mode:summarize(rr) for mode,rr in by_mode.items()},paired_clock_sensitivity=diffs,
        verified_examples=[r for r in by_mode['VERIFIED'] if r['status']=='COMPLETE'],
        limits='M15 H4 lifecycle observations are distinct from close-only H4 v5 rejection; same-bar ambiguity stays explicit. Intervals descriptive, not validation or execution.')
    (OUT/'report.json').write_text(json.dumps(agg,indent=2),encoding='utf-8')
    print(json.dumps({k:agg[k] for k in ('coverage','sessions','variants','paired_clock_sensitivity')}))
if __name__=='__main__':main()

