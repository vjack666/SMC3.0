"""EURUSD London/NY ICT M15 observational replay; never trades."""
from pathlib import Path
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from statistics import mean
from collections import Counter
from hashlib import sha256
from math import sqrt
import csv, json, sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from diario import config, connection, mt5
from sesiones import opening_schedule
from ny_box_full_core import clock_offset

START, END, HOLD = date(2024,11,27), date(2026,11,27), date(2026,6,1)
STEP=900
OUT=ROOT/'reports'/'eurusd_stoch_london_ny'
SPEC=dict(symbol='EURUSD', from_inclusive=str(START), to_exclusive=str(END),
 holdout_from=str(HOLD), days='Mon-Fri, daily levels from preceding existing MT5 D1',
 clock='Date-stamped evidence only in verified track; +2 and seasonal +2/+3 as separate hypothetical tracks with dated evidence overriding',
 session='08:00 Europe/London, 08:00 America/New_York ICT (not NYSE); separately 17:00 local each as a study cutoff; primary NY 12:00 local',
 rules='Price pattern frozen as of NY 08:00. First pre-NY PDH/PDL event from London, excluding same-bar two-sided sweeps and days where both sides had an event. Sweep requires close strictly back; break requires prior close not outside and new close beyond. Failed break closes back within 4 subsequent M15 before NY; retest touches level and remains beyond on the close. No look-ahead.',
 stoch='14,3,3 simple; report prior-day proportions K>=80/K<=20; compare presence/absence of context on identical price-event families. Context for sweep/failure: prior proportion >=25% on swept side plus K at NY open moved away by >=5 points over 3 bars. For break: K moved along >=5 over 3 bars and is on directional side of 50. Thresholds fixed, not optimized.',
 outcome='NY noon close beyond pre-NY London box extreme in expected direction = confirms; beyond opposite extreme = contrary; otherwise inside. Expected direction: opposite side for sweeps and failed breaks, same side for breaks. Also record 17:00 and 08:15 NY. No P&L or calls.')

def stamp(d, h=0, zone=timezone.utc):
    return int(datetime.combine(d,time(h),zone).timestamp())

def stoch(rows):
    raw=[]; ks=[]; ds=[]
    def sma(a):
        return mean(a[-3:]) if len(a)>=3 and None not in a[-3:] else None
    for i,r in enumerate(rows):
        w=rows[max(0,i-13):i+1]
        hi=max(v[2] for v in w); lo=min(v[3] for v in w)
        raw.append(100*(r[4]-lo)/(hi-lo) if len(w)==14 and hi>lo else None)
        ks.append(sma(raw)); ds.append(sma(ks))
    return {r[0]:(k,d) for r,k,d in zip(rows,ks,ds)}

def bar_event(r,p,level,side):
    wick=r[2] if side==1 else r[3]
    c=(r[4]-level)*side
    if (wick-level)*side>0:
        if c<0: return 'SWEEP'
        if c>0 and (p[4]-level)*side<=0: return 'BREAK'
    if r[3]<=level<=r[2]: return 'TOUCH'
    return 'OUTSIDE' if c>0 else 'NONE'

def london_pattern(seq,m,pdh,pdl):
    found=[]
    for side,level in ((1,pdh),(-1,pdl)):
        hits=[(i,r,bar_event(r,m[r[0]-STEP],level,side)) for i,r in enumerate(seq)]
        hits=[x for x in hits if x[2] in ('SWEEP','BREAK')]
        if not hits: continue
        i,r,kind=hits[0]
        after=seq[i+1:]
        failure=next((x[0]+STEP for x in after[:4] if (x[4]-level)*side<0),None) if kind=='BREAK' else None
        retest=next((x[0]+STEP for x in after if (failure is None or x[0]+STEP<failure)
                      and x[3]<=level<=x[2] and (x[4]-level)*side>0),None) if kind=='BREAK' else None
        if kind=='BREAK':
            if failure: kind='FAILED_BREAK'
            elif len(after)<4: kind='PENDING_BREAK'
        found.append(dict(side=side,level=level,kind=kind,when=r[0]+STEP,fail=failure,retest=retest))
    return found

def envelope(rows):
    return [min(r[3] for r in rows), max(r[2] for r in rows)] if rows else None

def outcome(price,box,side):
    if price is None:return 'MISSING'
    lo,hi=box
    if lo<=price<=hi:return 'INSIDE'
    return 'CONFIRMS' if (price>hi)==(side==1) else 'CONTRARY'

def raw():
    data={}
    with connection(config()):
        for tf in ('D1','M15'):
            v={}
            a=stamp(START-timedelta(days=15))
            stop=stamp(END)+3*3600
            while a<stop:
                b=min(a+86400*85,stop)
                block=mt5.copy_rates_range('EURUSD',getattr(mt5,'TIMEFRAME_'+tf),
                  datetime.fromtimestamp(a,timezone.utc),datetime.fromtimestamp(b-1,timezone.utc))
                if block is None or not len(block): raise RuntimeError((tf,a,mt5.last_error()))
                for r in block:
                    t=int(r['time']); row=(t,*(float(r[f]) for f in ('open','high','low','close')))
                    if t in v and row!=v[t]:raise ValueError(('duplicate',tf,t))
                    if not row[3]<=min(row[1],row[4])<=max(row[1],row[4])<=row[2]:raise ValueError(row)
                    v[t]=row
                a=b
            data[tf]=dict(sorted(v.items()))
    return data

def dates():
    for n in range((END-START).days):
        d=START+timedelta(days=n)
        if d.weekday()<5:yield d

def dated_evidence():
    ev={}
    folder=ROOT/'reports'/'ict3_london'/'snapshots'
    for p in folder.glob('????-??-??/london_0815/freshness_report.json'):
        d=json.loads(p.read_text(encoding='utf-8-sig'))
        off=d.get('broker_clock_offset_seconds')
        if off in (0,7200,10800):ev[p.parent.parent.name]=[off,str(p.relative_to(ROOT))]
    return ev

def run_case(day,offset, m,d,prev,k):
    L, N=[int(t.timestamp())+offset for _,_,_,t in opening_schedule(day)]
    Lend=stamp(day,17,ZoneInfo('Europe/London'))+offset
    Nend=stamp(day,17,ZoneInfo('America/New_York'))+offset
    Noon=stamp(day,12,ZoneInfo('America/New_York'))+offset
    daykey=stamp(day)
    r={'date':str(day),'offset':offset,'split':'holdout' if day>=HOLD else 'earlier'}
    def window(a,b):
        return [m[t] for t in range(a,b,STEP)] if all(t in m for t in range(a,b,STEP)) else None
    def label(t):
        return datetime.fromtimestamp(t-offset,timezone.utc).astimezone(ZoneInfo('America/Guayaquil')).isoformat()
    p=prev.get(daykey)
    if p is None:return {**r,'status':'MISSING_D1'}
    a=window(L-STEP,N+STEP)
    if a is None:return {**r,'status':'MISSING_OPENINGS_OR_PRE_NY'}
    # Previous MT5 D1 can be shortened, e.g. before weekend. Report actual
    # available previous-day indicator bars; refuse large same-day holes.
    yp=[t for t in range(p,p+86400,STEP) if t in m]
    prevvals=[k[t][0] for t in yp if k[t][0] is not None]
    good_prev=len(prevvals)>=80 and len(prevvals)==len(yp) and len(yp)>0 and len(yp)==(yp[-1]-yp[0])//STEP+1 and yp[0]<=p+4*STEP
    above=mean(v>=80 for v in prevvals) if good_prev else None
    below=mean(v<=20 for v in prevvals) if good_prev else None
    pdh,pdl=d[p][2:4]
    pre=a[1:-1]; box=envelope(pre)
    patterns=london_pattern(pre,m,pdh,pdl)
    opening={}
    for name,t in (('London',L),('NY',N)):
        b=m[t]; previous=m[t-STEP]
        start_to_cut=window(daykey,t+STEP)
        opening[name]=dict(time_ec=label(t),cut_ec=label(t+STEP),ohlc=b[1:],
           prior_high_inside=b[3]<=pdh<=b[2],prior_low_inside=b[3]<=pdl<=b[2],
           PDH=bar_event(b,previous,pdh,1),PDL=bar_event(b,previous,pdl,-1),
           day_range_at_cut=envelope(start_to_cut) if start_to_cut is not None else None,
           london_high=bar_event(b,previous,box[1],1) if name=='NY' else None,
           london_low=bar_event(b,previous,box[0],-1) if name=='NY' else None,
           stoch_before=k[t-STEP],stoch_at_close=k[t],
           recent_k_delta=(k[t-STEP][0]-k[t-4*STEP][0]) if t-4*STEP in k and
                       None not in (k[t-STEP][0],k[t-4*STEP][0]) else None)
    def close_window(cut,origin):
        bars=window(origin,cut)
        return dict(time_ec=label(cut),close=bars[-1][4] if bars else None,
                    range=envelope(bars),stoch=k[cut-STEP] if bars else None)
    ny_after=window(N+STEP,Noon) or []
    ny_retests={}
    for name,lev,side in (('PDH',pdh,1),('PDL',pdl,-1),('London_H',box[1],1),('London_L',box[0],-1)):
        break_t=next((b[0] for b in [m[N],*ny_after] if bar_event(b,m[b[0]-STEP],lev,side)=='BREAK'),None)
        if break_t is not None:
            for b in ny_after:
                if b[0]<=break_t:continue
                if (b[4]-lev)*side<0:break
                if b[3]<=lev<=b[2] and (b[4]-lev)*side>0:
                    ny_retests[name]=label(b[0]+STEP)
                    break
    r.update(status='OK',PDH=pdh,PDL=pdl,openings=opening,pre_NY_london_range=box,patterns=patterns,
     prior_k_ge80=above,prior_k_le20=below,prior_m15_stoch_n=len(prevvals),ny_retests_until_noon=ny_retests,
     london_17=close_window(Lend,L),ny_12=close_window(Noon,N),ny_17=close_window(Nend,N))
    if len(patterns)==1 and patterns[0]['kind']!='PENDING_BREAK':
        f=patterns[0]; side=f['side']; kind=f['kind']
        expected=side if kind=='BREAK' else -side
        now=opening['NY']['stoch_before'][0]; delta=opening['NY']['recent_k_delta']
        if kind=='BREAK':
            context=None if None in (now,delta) else delta*side>=5 and (now-50)*side>=0
        else:
            proportion=above if side==1 else below
            context=None if proportion is None or delta is None else proportion>=.25 and delta*expected>=5
        r.update(family=kind,side=side,pattern_time_ec=label(f['when']),context=context,
          ny_opening_result=outcome(m[N][4],box,expected),noon_result=outcome(r['ny_12']['close'],box,expected),
          closing_result=outcome(r['ny_17']['close'],box,expected))
    return r

def rate(rows):
    n=len(rows); y=sum(r['noon_result']=='CONFIRMS' for r in rows)
    if not n:return {'n':0}
    p=y/n; z=1.95996398454; denom=1+z*z/n
    mid=(p+z*z/(2*n))/denom; h=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/denom
    return dict(n=n,y=y,p=p,wilson95=[max(0,mid-h),min(1,mid+h)],outcomes=dict(Counter(r['noon_result'] for r in rows)))

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'protocol.json').write_text(json.dumps(SPEC,indent=2),encoding='utf-8')
    rawdata=raw(); m=rawdata['M15']; d=rawdata['D1']; prev=dict(zip(list(d)[1:],d))
    k=stoch(list(m.values())); ev=dated_evidence()
    summary={}; allrows=[]
    for name in ('verified','fixed_plus2','seasonal_plus2_plus3'):
        # Labels of the shared broker offset scenarios are mapped in caller.
        rows=[]
        for day in dates():
            off=ev.get(str(day),[None])[0]
            if off is None and name!='verified':
                off=clock_offset('fixed_plus2' if name=='fixed_plus2' else 'seasonal_plus2_plus3',day)
            row=run_case(day,off,m,d,prev,k) if off is not None else dict(date=str(day),status='UNVERIFIED_OFFSET')
            rows.append(dict(row,track=name,clock_evidence=str(day) in ev))
        allrows.extend(rows)
        valid=[r for r in rows if r.get('family') and r.get('context') is not None and r.get('noon_result')!='MISSING']
        slices={}
        for split in ('earlier','holdout','all'):
            for family in ('SWEEP','FAILED_BREAK','BREAK'):
                group=[r for r in valid if r['family']==family and (split=='all' or r['split']==split)]
                slices[f'{split}/{family}']={key:rate([r for r in group if flag is None or r['context']==flag])
                  for key,flag in [('price_only_same_eligible',None),('context_yes',True),('context_no',False)]}
        examples={}
        for family in ('SWEEP','FAILED_BREAK','BREAK'):
            examples[family]=[dict(date=r['date'],side=r['side'],at=r['pattern_time_ec'],noon=r['noon_result'])
             for r in valid if r['family']==family and r['context'] and r['noon_result']=='CONTRARY'][:3]
        summary[name]=dict(coverage=dict(Counter(r['status'] for r in rows)),slices=slices,counterexamples=examples)
    (OUT/'days.json').write_text(json.dumps(allrows,ensure_ascii=False,indent=1),encoding='utf-8')
    report=dict(protocol=SPEC,dataset={t:dict(n=len(rs),first=min(rs),last=max(rs),sha256=sha256(repr(list(rs.values())).encode()).hexdigest()) for t,rs in rawdata.items()},dated_evidence=ev,tracks=summary)
    (OUT/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    flat=('track','date','status','clock_evidence','offset','split','PDH','PDL','family','side','pattern_time_ec','prior_k_ge80','prior_k_le20','context','ny_opening_result','noon_result','closing_result')
    with (OUT/'days.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=flat);w.writeheader();w.writerows({k:r.get(k) for k in flat} for r in allrows)
    for n,s in summary.items():
        print(n,s['coverage'])
        for name,g in s['slices'].items():
            print(name,*(f'{v.get("y",0)}/{v["n"]}' for v in g.values()))
        print(s['counterexamples'])

if __name__=='__main__':main()

