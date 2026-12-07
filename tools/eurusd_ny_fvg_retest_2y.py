import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from bisect import bisect_left,bisect_right
from collections import Counter
from datetime import datetime,date,time,timedelta,timezone
from hashlib import sha256
import csv,json,statistics
from zoneinfo import ZoneInfo
from diario import config,connection,mt5
from ict import closed_frame,daily_break_studies,engine,ict3_payload,complete_ict_observation
from ict3_confirm import _closed_bars,_pivots
from ny_box_full_core import clock_offset
from sesiones import opening_schedule
import pandas as pd

BEGIN=date(2024,11,27)
CONTRAST='--eurcad' in sys.argv
END=date(2026,11,23) if CONTRAST else date(2026,11,27)
WIDE='--wide' in sys.argv
S='EURCAD' if CONTRAST else 'EURUSD'; D=5
OUT=ROOT/'reports'/(S.lower()+'_ny_fvg_retest_2y'+('_wide' if WIDE else ''))
SPEC={'symbol':S,'contrast_cutoff_note':'Nov 23–27 excluded when EURCAD because recent reference was not dated' if CONTRAST else None,'date_begin':str(BEGIN),'date_end_exclusive':str(END),'signal_window':('EXPLORATORY 07:30 <= opening < 09:00 NY; acceptance <= 09:15 NY' if WIDE else '08:00 <= opening < 08:30 America/New_York ICT; acceptance <= 08:45 NY'),'exposure_window':'first M5 defense by NY +120 min; fixed 60 min after defense; no stop intrabar, no TP; exit at next M5 open after M15 invalidation or horizon','arms':'A defense; M5-only mobile and fixed; B full ICT3-CONT-v1 (native engine, aligned M1 where available)','clock':'verified date only; fixed +2 and seasonal +2/+3 separately. Known dated evidence overrides assumptions.','fees':'gross, and spread proxy from M5 opening-bar metadata separately; no commissions/slippage or actual fills','exclude_reference_date':str(END),'m15_warmup':550,'m5_warmup':550}
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'protocol.json').write_text(json.dumps(SPEC,indent=2),encoding='utf-8')
def enc(d): return int(datetime.combine(d,time(),timezone.utc).timestamp())
def gua(t,off): return datetime.fromtimestamp(t-off,timezone.utc).astimezone(ZoneInfo('America/Guayaquil')).isoformat() if t is not None else None
def evidence():
 obs={}
 for p in (ROOT/'reports'/'ict3_london'/'snapshots').glob('????-??-??/london_0815/freshness_report.json'):
  d=json.loads(p.read_text(encoding='utf-8-sig')); o=d.get('broker_clock_offset_seconds')
  if o in (0,7200,10800):obs[p.parent.parent.name]=(o,str(p.relative_to(ROOT)))
 return obs
def get_raw():
 arrays={}; failures={}
 with connection(config()):
  info=mt5.symbol_info(S)
  for tf in ('D1','M15','M5','M1'):
   raw={}
   stride=14 if tf=='M1' else 90
   start=BEGIN-timedelta(days=14); endpoint=END+timedelta(days=1)
   while start<endpoint:
    stop=min(endpoint,start+timedelta(days=stride))
    data=mt5.copy_rates_range(S,getattr(mt5,'TIMEFRAME_'+tf),
         datetime.fromtimestamp(enc(start),timezone.utc),datetime.fromtimestamp(enc(stop)-1,timezone.utc))
    if data is None or not len(data): failures.setdefault(tf,[]).append((str(start),str(stop),mt5.last_error()))
    else:
     for r in data:
      k=int(r['time']); v=tuple(float(r[x]) for x in ('open','high','low','close'))
      if k>enc(END):continue
      if tf=='D1' and k==enc(END):v=(0.0,)*4
      spread=0 if tf=='D1' and k==enc(END) else int(r['spread'])
      if k in raw and raw[k]!=(k,*v,spread):raise RuntimeError('conflicting duplicates')
      raw[k]=(k,*v,spread)
    start=stop
   arrays[tf]=[raw[k] for k in sorted(raw)]
 return info.digits,float(info.point),arrays,failures
dig,point,rr,failures=get_raw();assert dig==D
rows={tf:[r[:5] for r in xs] for tf,xs in rr.items()}
times={tf:[r[0] for r in xs] for tf,xs in rows.items()}
look={tf:{r[0]:r for r in xs} for tf,xs in rr.items() if tf in ('M5','M15')}
endtime=enc(END)
allbreaks=daily_break_studies(rows['D1'],closed_frame(rows['M15'],'M15',endtime),endtime,symbol=S,digits=dig)
br={r['session_open']:r for r in allbreaks if r['direction']==-1 and r['state']=='ACCEPTED_BREAK_WAIT_RETEST'}
ev=evidence()
def manifest():
 return {tf:dict(count=len(xs),first=xs[0][0] if xs else None,last=xs[-1][0] if xs else None,sha256=sha256(json.dumps(xs,separators=(',',':')).encode()).hexdigest()) for tf,xs in rr.items()}
(OUT/'coverage.json').write_text(json.dumps(dict(data=manifest(),failed_ranges=failures,verified_offsets=ev),indent=2),encoding='utf-8')
print('COVERAGE',manifest(),'EVIDENCE',ev,flush=True)
_,_,feed,_,_=engine()
def subset(tf,cut,n=551):
 i=bisect_right(times[tf],cut)
 return rows[tf][max(0,i-n):min(len(rows[tf]),i+1)]
def raw_event(b,cut):
 f=closed_frame(subset('M15',cut),'M15',cut)
 zones=feed({'M15':f},pd.Timestamp(cut,unit='s',tz='UTC'),exec_tf='M15',include_sequence=False,symbol=S)['zones']['M15']
 return ict3_payload([b],zones,f,cut,symbol=S)['events'][0]
def lower(cut):
 return (dig,point,{tf:subset(tf,cut) for tf in ('M5','M1')},())
def enrich(raw,cut):
 return complete_ict_observation(dict(asof=cut,ict3={'events':[raw]}),dig,lambda:lower(cut),cut)[0]['ict3']['events'][0]
def make_trade(entry,invalid,horizon,ref_stop):
 if entry is None:return None
 end=min(invalid or horizon,horizon)
 if entry>=end:return None
 a=look['M5'][entry]; exit=look['M5'][end]
 win=[look['M5'][t] for t in range(entry,end,300)]
 gross=(a[1]-exit[1])*10000
 return dict(entry=entry,exit=end,px=a[1],end_px=exit[1],mfe=round((a[1]-min(r[3] for r in win))*10000,3),mae=round((max(r[2] for r in win)-a[1])*10000,3),gross=round(gross,3),r=round(gross/((ref_stop-a[1])*10000),4) if ref_stop is not None and ref_stop>a[1] else None,spread_proxy=round(gross-exit[5]*point*10000,3) if exit[5]>0 else None)
def case(b,ny):
 hit=None; prior=Counter(); maturity=ny+7200; active=None
 for stamp in range(b['accept_time'],maturity+1,300):
  if stamp%900==0:active=raw_event(b,stamp)
  if active['current_state'] in ('POI_INVALID','ACCEPTANCE_LOST','EXPANSION_NO_ENTRY'):break
  if active['current_state']!='RETESTING_POI':continue
  p=next((p for p in active['poi_candidates'] if p['zone_id']==active['primary_poi']),None)
  if not p or p['kind']!='FVG':continue
  enriched=enrich(active,stamp)
  if enriched.get('defense_at') is not None:
   hit=(p,active,stamp,enriched.get('stop_price'));break
 if hit is None:return {'classification':'NO_FVG_RETEST_DEFENSE_WITHIN_WINDOW','last_state':active['current_state'] if active else None}
 p,a,d,ref_stop=hit; horizon=d+3600
 if any(t not in look['M5'] for t in range(d,horizon+1,300)) or any(t not in look['M15'] for t in range(((d+899)//900)*900-900,horizon,900)):
  return {'classification':'INCOMPLETE_EVENT_WINDOW'}
 first=p['confirmed_at']; high=p['high']; low=p['low']
 m15trace=[]; invalid=None
 for t in range((first//900)*900-900,horizon,900):
  bar=look['M15'].get(t)
  if bar is None or t+900>horizon: continue
  _,o,h,l,c,sp=bar
  if t+900==p['confirmed_at']:kind='CONFIRMED'
  elif c>high and t>=p['confirmed_at']:kind='INVALID_CLOSE'
  elif h>=high and l<=high:kind='FULL_FILL_OR_WICK_CROSS'
  elif h>=low and l<=high:kind='PARTIAL_TOUCH'
  else:kind='NO_TOUCH'
  m15trace.append(dict(at=t+900,ohlc=[o,h,l,c],kind=kind,close_location='above' if c>high else 'below' if c<low else 'inside',wick_cross=h>high))
  if t+900>=d and c>high:
   invalid=t+900;break
 m5trace=[]; fixed=None; mobile_at=None; fixed_at=None; full_at=None; m1_seen=False; latest=None; states={}; prior_valid=True
 for t in range(d,horizon+1,300):
  if invalid and t>=invalid:break
  b5=_closed_bars(subset('M5',t),'M5',t)
  lows=[v for v in _pivots(b5,dig) if v['kind']=='L' and v['confirmed_at']<t]
  current=lows[-1] if lows else None
  if t==d:fixed=current
  close=b5[-1]['close']
  for which,pivot in (('mobile',current),('fixed',fixed)):
   if pivot and round(close,dig)<pivot['price']:
    if which=='mobile' and mobile_at is None:mobile_at=t
    if which=='fixed' and fixed_at is None:fixed_at=t
  anchor=t-t%900
  if anchor not in states:states[anchor]=raw_event(b,anchor)
  q=states[anchor]
  z=next((v for v in q['poi_candidates'] if v['zone_id']==q['primary_poi']),{})
  if (z.get('low'),z.get('high'),z.get('confirmed_at'))!=(p['low'],p['high'],p['confirmed_at']):prior_valid=False
  r=enrich(q,t) if q['current_state']=='RETESTING_POI' and prior_valid else q
  m1earliest=bisect_left(times['M1'],t-550*60)
  m1end=bisect_right(times['M1'],t-60)
  m1_seen |= m1end-m1earliest>0
  decision=r.get('decision_trace') or {}
  if full_at is None and decision.get('outcome')=='OBSERVABLE': full_at=t
  latest=decision.get('reason') or q['current_state']
  m5trace.append(dict(at=t,close=close,pivot=current,fixed=fixed,full_verdict=latest,
     state=r['current_state'],m5_break_at=r.get('m5_structure_at')))
 return dict(classification='ELIGIBLE',zone=p,defense=d,horizon=horizon,invalid=invalid,changed_pivot=len({x['pivot']['at'] for x in m5trace if x['pivot']})>1,
    zone_replaced=not prior_valid,m1_available=m1_seen,full_end=latest,
    A=make_trade(d,invalid,horizon,ref_stop),B=make_trade(full_at,invalid,horizon,ref_stop),
    mobile=make_trade(mobile_at,invalid,horizon,ref_stop),fixed=make_trade(fixed_at,invalid,horizon,ref_stop),
    m15=m15trace,m5=m5trace,stop_reference_at_defense=ref_stop)
cases={}; trials=[]
days=[BEGIN+timedelta(days=i) for i in range((END-BEGIN).days)]
for mode in ('verified','fixed_plus2','seasonal_plus2_plus3'):
 for day in days:
  if day.weekday()>4:continue
  key=str(day)
  evidence_value=ev[key][0] if key in ev else None
  off=evidence_value if evidence_value is not None else clock_offset(mode,day)
  rec={'scenario':mode,'day':key,'offset':off};trials.append(rec)
  if off is None:rec['classification']='UNVERIFIED_OFFSET';continue
  ny=int(opening_schedule(day)[1][3].timestamp())+off
  if ny not in look['M15'] or any(ny+i not in look['M15'] for i in range(-1800 if WIDE else 0,7200,900)):
   rec['classification']='NO_COMPLETE_OPENING_COVERAGE';continue
  j=bisect_right(times['D1'],ny)-1
  if j<1:rec['classification']='NO_D1';continue
  b=br.get(times['D1'][j])
  if b is None or not(ny+(-1800 if WIDE else 0)<=b['signal_open']<ny+(3600 if WIDE else 1800) and b['accept_time']<=ny+(4500 if WIDE else 2700)):
   rec['classification']='NO_ACCEPTED_PDL_BREAK_IN_OPENING_WINDOW';continue
  ck=(key,off)
  if ck not in cases:
   cases[ck]=case(b,ny)
   print('CASE',key,off,cases[ck]['classification'],flush=True)
  v=cases[ck];rec.update(v, opening=ny, event=b['event_id'],pdl=b['level'],signal=b['signal_close'],accepted=b['accept_time'])
  for f in ('opening','signal','accepted','defense','invalid','horizon'):
   if f in rec:rec[f+'_ecuador']=gua(rec[f],off)
  for trail in ('m15','m5'):
   for v in rec.get(trail,[]):v['time_ecuador']=gua(v['at'],off)
  for a in ('A','B','mobile','fixed'):
   if rec.get(a):
    rec[a]=dict(rec[a],entry_ecuador=gua(rec[a]['entry'],off),exit_ecuador=gua(rec[a]['exit'],off))
 (OUT/'cases.json').write_text(json.dumps(trials,ensure_ascii=False,indent=1),encoding='utf-8')
summary={}
for mode in ('verified','fixed_plus2','seasonal_plus2_plus3'):
 t=[x for x in trials if x['scenario']==mode]; selected=[x for x in t if x['classification']=='ELIGIBLE']
 row=dict(screens=Counter(a['classification'] for a in t),m1_coverage=sum(a['m1_available'] for a in selected),changed_pivot=sum(a['changed_pivot'] for a in selected),changed_zone=sum(a['zone_replaced'] for a in selected))
 for arm in ('A','B','mobile','fixed'):
  v=[a[arm] for a in selected if a.get(arm)]
  row[arm]=dict(n=len(v),no_trade=len(selected)-len(v),positive=sum(x['gross']>0 for x in v),mean_gross=statistics.mean(x['gross'] for x in v) if v else None,median_gross=statistics.median(x['gross'] for x in v) if v else None,mean_mfe=statistics.mean(x['mfe'] for x in v) if v else None,mean_mae=statistics.mean(x['mae'] for x in v) if v else None,spread_n=sum(x['spread_proxy'] is not None for x in v),mean_spread_proxy=statistics.mean(x['spread_proxy'] for x in v if x['spread_proxy'] is not None) if any(x['spread_proxy'] is not None for x in v) else None)
 row['fixed_mobile_disagree_n']=sum((x['fixed'] or {}).get('entry')!=(x['mobile'] or {}).get('entry') for x in selected)
 summary[mode]=row
(OUT/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2),flush=True)

