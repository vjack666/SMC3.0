"""Two-year paired historical replay. MT5 market data only; no order API."""
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import json, csv, html
import numpy as np
from eurusd_stoch_london_ny import stamp, stoch
from diario import mt5, config, connection
from sesiones import opening_schedule

START, END = date(2024,11,27), date(2026,11,27)
S=900
P=100000
OUT=Path('reports/ict3_stop_1_vs_5')
CLOCK=Path('reports/eurusd_stoch_london_ny_clock_audit/clock_by_date.json')
SPEC={
'period':'2024-11-27 through 2026-11-26 inclusive; weekdays; one common MT5 broker clock per day',
'clock':'Principal: dated EURUSD ALIGNED_H1 cross-feed evidence; EURCAD inherits same server clock, not independently aligned. Exploratory: dated evidence where available, otherwise NY DST +2/+3 or fixed +2; never pooled with principal.',
'patterns':'London: direction of first closed M15 body, first same-direction FVG closing on M15 #2–#4, middle bar body in direction. NY: first body crossing first M15 range boundary on M15 #2–#5; require same-direction FVG on breakout close for NY_A; independently test fresh same-direction FVG at NEXT close if still outside, NY_B. No searching for a better candidate later. Cross-open contiguous FVG allowed. London anchors opening extreme; NY anchors own confirmation extreme. These are explicit operational proxies; the NY A/B differ from one another, not the two buffers.',
'context':'Previous closed D1 high/low, latest pre-London sweep direction since broker midnight (cross plus return on close), London opening %K/%D and formation %K/%D captured, not entry gates. No volatility/ATR filter.',
'entry':'Near edge, identical designated price in both arms; only first post-confirmation M15 can activate; long Ask <= entry, short Bid >= entry; require directional stop still beyond contemporaneous executable exit side. No delayed retry if first executable touch fails. Separate visual Bid retest from executable touch. Invalidation during pending window is evaluated only at the close, at expiry.',
'exit':'Fixed stop 1 or 5 quote points beyond anchor; fixed target 2R from designated limit price; 2h after confirmation max (including entry window); Bid both exits for long, Ask both exits for short. Stop quote equality counts. First target/stop in monotone tick sequence; conflicting same-ms boundary if order affects outcome -> unknown. Limit fill modeled at designated price, no improvement; no commission, slippage or broker fill constraints. No money balance/PnL.',
'quality':'All M15 bars contiguous through horizon; actual paired ticks cross-checked bar-by-bar against terminal Bid OHLC; missing, mismatched, crossed ticks and ambiguous time order separate. This cannot certify absence of undocumented gaps in Ask. No imputation. No live orders.'
}

def span(bars, start, stop, step):
    rows=[bars.get(t) for t in range(start,stop,step)]
    return None if any(row is None for row in rows) else rows

def gap(a,b,c,direction,step):
    if b[0]-a[0]!=step or c[0]-b[0]!=step:
        return None
    if direction==1 and c[3]>a[2]:
        return a[2],c[3]
    if direction==-1 and c[2]<a[3]:
        return c[2],a[3]

def dt(t):return datetime.fromtimestamp(t,timezone.utc)
def point(x):return round(x*P)
def arm(direction,e,anchor,buf,ms,bid,ask,expiry):
    sl=anchor-direction*buf
    risk=direction*(e-sl)
    if risk<=0:return {'status':'STOP_INVALID','sl':sl}
    tp=e+direction*2*risk
    o=dict(sl=sl,tp=tp,risk_points=risk)
    hits=np.flatnonzero((ms<expiry)&((ask<=e) if direction==1 else (bid>=e)))
    if not len(hits):return dict(o,status='NO_EXECUTABLE_TOUCH')
    i=int(hits[0]); x=bid if direction==1 else ask
    o.update(future_entry_tick=int(ms[i]),bid_at_entry=int(bid[i]),ask_at_entry=int(ask[i]))
    if direction*(int(x[i])-sl)<=0:return dict(o,status='SPREAD_DISCARD')
    stop=(x-sl)*direction<=0; target=(x-tp)*direction>=0
    ix=np.flatnonzero((stop|target)&(np.arange(len(ms))>i))
    if not len(ix):return dict(o,status='OPEN')
    j=int(ix[0])
    if (ms[j]==ms[i] and np.any((stop|target)&(ms==ms[j])&(np.arange(len(ms))<i))) or (np.any(stop&(ms==ms[j])) and np.any(target&(ms==ms[j]))):return dict(o,status='AMBIGUOUS_TICK')
    return dict(o,status='STOP' if stop[j] else 'TP',exit_tick=int(ms[j]),exit_quote=int(x[j]))

def paired(rows,ticks,start):
    if ticks is None or not len(ticks):return None,'NO_TICKS'
    ms=ticks['time_msc']; idx=(ms>=start*1000)&(ms<(start+len(rows)*S)*1000)
    ms=ms[idx]; a=ticks['ask'][idx]; b=ticks['bid'][idx]
    if not len(ms):return None,'NO_TICKS'
    if np.any(~np.isfinite(a)|~np.isfinite(b)|(b<=0)|(a<b)) or np.any(np.diff(ms)<0):return None,'INVALID_TICKS'
    a=np.rint(a*P).astype('int64'); b=np.rint(b*P).astype('int64')
    bins=np.searchsorted(ms,np.arange(start,start+(len(rows)+1)*S,S,dtype='int64')*1000)
    for r,i,j in zip(rows,bins,bins[1:]):
        if i==j:return None,'TICK_BAR_EMPTY'
        section=b[i:j]
        if (b[i],section.max(),section.min(),b[j-1])!=tuple(map(point,r[1:5])):return None,'TICK_BAR_MISMATCH'
    return (ms,b,a),None

def fvg(w,i,d):
    if i<2:return None
    a,b,c=w[i-2:i+1]
    return gap(a,b,c,d,S) if (b[4]-b[1])*d>0 else None

def select(w,session):
    opening=w[1]
    if session=='London':
        d=int(opening[4]>opening[1])-int(opening[4]<opening[1])
        if d:
            for i in range(2,5):
                if z:=fvg(w,i,d):return {'LONDON':(i,d,z,opening)}
        return {}
    for i in range(2,6):
        r=w[i]
        d=1 if r[1]<=opening[2]<r[4] else -1 if r[1]>=opening[3]>r[4] else 0
        if not d:continue
        out={}
        if z:=fvg(w,i,d):out['NY_A']=(i,d,z,r)
        n=w[i+1]
        if ((n[4]-opening[2])*d>0 if d==1 else n[4]<opening[3]) and (z:=fvg(w,i+1,d)):out['NY_B']=(i+1,d,z,n)
        return out
    return {}

def load_bars(symbol,tf):
    result={}
    a=stamp(START)-21*86400
    end=stamp(END)+86400
    while a<end:
        b=min(end,a+45*86400)
        rows=mt5.copy_rates_range(symbol,getattr(mt5,'TIMEFRAME_'+tf),dt(a),dt(b-1))
        if rows is not None:
            for r in rows:
                t=int(r['time'])
                o,h,l,c=(float(r[k]) for k in ('open','high','low','close'))
                if l<=min(o,c)<=max(o,c)<=h:result[t]=(t,o,h,l,c)
        a=b
    return dict(sorted(result.items()))

def nyoff(day):
    return 10800 if datetime.combine(day,time(12),ZoneInfo('America/New_York')).dst() else 7200

def classify_symbol(sym,dates,aligned):
    m=load_bars(sym,'M15'); d1=load_bars(sym,'D1')
    if not m or not d1:raise RuntimeError((sym,mt5.last_error()))
    print(sym,'M15',len(m),dt(min(m)),dt(max(m)),'D1',len(d1),flush=True)
    prev={k:d1[j] for j,k in zip(list(d1),list(d1)[1:])}
    osc=stoch(list(m.values()))
    cases=[]
    for di,day in enumerate(dates):
        midnight=stamp(day)
        evidence=aligned.get(str(day))
        tracks={'principal':evidence,'seasonal':evidence or nyoff(day),'fixed2':evidence or 7200}
        # One fetch per unique symbol/date/offset/confirmation, including shared tracks.
        tick_cache={}
        sessions={}
        for track,off in tracks.items():
            for sj,(_,_,_,at) in enumerate(opening_schedule(day)):
                kinds=('LONDON',) if sj==0 else ('NY_A','NY_B')
                start=int(at.timestamp())+(off or 0)
                rowbase=dict(date=str(day),symbol=sym,track=track,offset=off,offset_evidence='EURUSD_H1' if evidence else 'ASSUMPTION',session='London' if sj==0 else 'NY_08_ET')
                if off is None:
                    cases.extend(dict(rowbase,pattern=k,status='CLOCK_UNKNOWN') for k in kinds); continue
                yesterday=prev.get(midnight)
                w=span(m,start-S,start+S*6,S)
                if not yesterday or not w:
                    cases.extend(dict(rowbase,pattern=k,status='M15_OR_D1_MISSING') for k in kinds); continue
                found=select(w,'London' if sj==0 else 'NY')
                lon0=int(opening_schedule(day)[0][3].timestamp())+off
                pre=[m[t] for t in range(midnight,lon0,S) if t in m]
                flags=[(r[0],q) for r in pre for q,hit in [('HIGH',r[2]>yesterday[2] and r[4]<yesterday[2]),('LOW',r[3]<yesterday[3] and r[4]>yesterday[3])] if hit]
                ctx=dict(pdh=yesterday[2],pdl=yesterday[3],pre_sweep='/'.join(sorted({f[1] for f in flags})) or 'NONE_OBSERVED',
                         pre_complete=len(pre)==(lon0-midnight)//S,opening_osc=osc.get(start))
                for k in kinds:
                    r=dict(rowbase,pattern=k,**ctx)
                    if k not in found:cases.append(dict(r,status='NO_SETUP'));continue
                    i,d,z,anchor=found[k]
                    born=w[i][0]+S; e=point(z[1] if d==1 else z[0]); an=point(anchor[3] if d==1 else anchor[2])
                    rr=span(m,born,born+8*S,S)
                    r.update(confirmed_broker=born,entry=e,anchor=an,side=d,fvg=z,formation_osc=osc.get(born-S),opening_broker=start)
                    if not rr:cases.append(dict(r,status='M15_HORIZON_MISSING'));continue
                    r['visual_retest']=point(rr[0][3])<=e if d==1 else point(rr[0][2])>=e
                    if born not in tick_cache:
                        ticks=mt5.copy_ticks_range(sym,dt(born),dt(born+8*S),mt5.COPY_TICKS_ALL)
                        tick_cache[born]=paired(rr,ticks,born)
                    qt,error=tick_cache[born]
                    if error:cases.append(dict(r,status=error));continue
                    r.update(status='PAIRED_TICKS',ticks=len(qt[0]),arms={str(n):arm(d,e,an,n,*qt,(born+S)*1000) for n in (1,5)})
                    cases.append(r)
        if (di+1)%65==0:print(sym,di+1,'/',len(dates),flush=True)
    return cases

def roll(rows):
    groups=defaultdict(list)
    for r in rows:groups[(r['track'],r['symbol'],r['pattern'])].append(r)
    agg=[]
    for (t,s,p),ls in sorted(groups.items()):
        valid=[r for r in ls if r['status']=='PAIRED_TICKS']
        hist=Counter(r['status'] for r in ls)
        a=Counter(r['arms']['1']['status'] for r in valid); b=Counter(r['arms']['5']['status'] for r in valid)
        transitions=Counter(r['arms']['1']['status']+' -> '+r['arms']['5']['status'] for r in valid)
        agg.append(dict(track=t,symbol=s,pattern=p,total=len(ls),coverage=dict(hist),paired=len(valid),one=dict(a),five=dict(b),transitions=dict(transitions),
                        visual_no=sum(not r['visual_retest'] for r in valid),
                        visual_retest_no_exec=sum(r['visual_retest'] and r['arms']['1']['status']==r['arms']['5']['status']=='NO_EXECUTABLE_TOUCH' for r in valid)))
    return agg

def tests():
    def seq(a):return np.array(a,dtype='int64')
    # Actual geometry at the two documented ticks, 5 still rejected for long.
    assert arm(1,160070,160070,5,seq([10]),seq([160056]),seq([160070]),11)['status']=='SPREAD_DISCARD'
    assert arm(-1,159935,159935,1,seq([10]),seq([159936]),seq([159957]),11)['status']=='SPREAD_DISCARD'
    assert arm(1,100,100,1,seq([10]),seq([99]),seq([100]),11)['status']=='SPREAD_DISCARD'
    assert arm(1,100,98,5,seq([10,12]),seq([96,114]),seq([100,115]),11)['status']=='TP'
    assert arm(-1,100,102,5,seq([10,12]),seq([100,90]),seq([101,91]),11)['status']=='OPEN'
    assert arm(1,100,98,5,seq([11]),seq([98]),seq([100]),11)['status']=='NO_EXECUTABLE_TOUCH'
    assert point(1.59905)-5==159900

def main():
    tests()
    OUT.mkdir(exist_ok=True)
    (OUT/'protocol.json').write_text(json.dumps(SPEC,indent=2,ensure_ascii=False),encoding='utf8')
    evidence={r['date']:r['best'] for r in json.loads(CLOCK.read_text(encoding='utf-8-sig')) if r['status']=='ALIGNED_H1' and r['best'] in (7200,10800)}
    dates=[START+timedelta(days=i) for i in range((END-START).days) if (START+timedelta(days=i)).weekday()<5]
    rows=[]
    for sym in ('EURCAD','EURUSD'):
        with connection(config()):
            info=mt5.symbol_info(sym)
            if not info or abs(info.point-1/P)>1e-10:raise RuntimeError('Unexpected native point size: '+sym)
            z=classify_symbol(sym,dates,evidence)
        (OUT/(sym+'.json')).write_text(json.dumps(z,separators=(',',':')),encoding='utf8')
        rows.extend(z)
    agg=roll(rows)
    (OUT/'summary.json').write_text(json.dumps(agg,indent=2),encoding='utf8')
    with (OUT/'cases.csv').open('w',newline='',encoding='utf-8-sig') as f:
        keys=['date','symbol','track','pattern','offset','offset_evidence','status','side','entry','anchor','visual_retest','pre_sweep','pdh','pdl','stop_1','result_1','stop_5','result_5']
        wr=csv.DictWriter(f,keys,extrasaction='ignore');wr.writeheader()
        for r in rows:
            v=dict(r)
            for n,a in r.get('arms',{}).items():v['stop_'+n]=a['sl']/P;v['result_'+n]=a['status']
            for key in ('entry','anchor'):
                if key in v:v[key]/=P
            wr.writerow(v)
    print('DONE',len(rows),len(agg),flush=True)

if __name__=='__main__':main()
