"""Same NY_B protocol across five FX pairs. Historical reads only."""
import csv, json, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path.cwd()/'tools'))
from ict3_stop_1_vs_5 import OUT,S,P,paired,arm,point,span,load_bars,dt,select,tests
from ict3_ny_wick_shadow import wick_rejection
from ict3_ny_rule_lab import margin
from diario import mt5,connection,config
from eurusd_stoch_london_ny import stamp
from sesiones import opening_schedule
from datetime import date

DEST=Path('reports/ict3_ny_five_pairs')
SYMBOLS=('EURCAD','EURUSD','GBPUSD','EURGBP','USDCAD')
TRACKS=('principal','seasonal','fixed2')
BASE=Path.home()/'Desktop/ICT3-Backtest-Site/dist/referencias.js'
tests()
j=json.loads(BASE.read_text('utf8').split('=',1)[1].rstrip(';\n'))
control={(r['symbol'],r['date'],r['track']):r for r in j['setups'] if r['pattern']=='NY_B'}
c=Path('reports/ict3_ny_prior_day/filtro_sombra_rechazo.csv')
control_mark={(r['pair'],r['date'],r['track']):r['mark_r'] for r in csv.DictReader(c.open(encoding='utf-8-sig'))}
schedule=[r for r in json.loads((OUT/'EURCAD.json').read_text('utf8')) if r['pattern']=='NY_B']
dates=sorted(set(r['date'] for r in schedule))
assert len(dates)==522 and dates[0]=='2024-11-27' and dates[-1]=='2026-11-26'
assert len(schedule)==len(dates)*len(TRACKS)
assert [r['offset'] is not None for r in schedule if r['track']=='principal'].count(True)==287
DEST.mkdir(exist_ok=True)
bars_coverage={}
out=[]
with connection(config()):
 for sym in SYMBOLS:
  info=mt5.symbol_info(sym)
  if info is None or abs(info.point-1/P)>1e-10:
   raise RuntimeError(f'{sym}: broker symbol missing or unexpected quote point')
  m=load_bars(sym,'M15'); d1=load_bars(sym,'D1')
  eligible=[t for t in m if dates[0]<=dt(t).date().isoformat()<=dates[-1] and dt(t).weekday()<5]
  bars_coverage[sym]=dict(m15=len(eligible),first=dt(min(eligible)).isoformat() if eligible else None,last=dt(max(eligible)).isoformat() if eligible else None,bars_dates=len({dt(t).date() for t in eligible}))
  print(sym,bars_coverage[sym],flush=True)
  cache={}
  for r in schedule:
   ds,tr,off=(r['date'],r['track'],r['offset'])
   day=date.fromisoformat(ds)
   row=dict(pair=sym,date=ds,clock=tr,offset=off,clock_evidence=r['offset_evidence'],status='CLOCK_UNKNOWN')
   out.append(row)
   if off is None:continue
   o=int(opening_schedule(day)[1][3].timestamp())+off
   previous=d1.get(stamp(day))
   prior_key=max((k for k in d1 if k<stamp(day)),default=None) if previous else None
   yesterday=d1.get(prior_key)
   w=span(m,o-S,o+6*S,S)
   if not w or not yesterday:row.update(status='M15_OR_D1_MISSING');continue
   found=select(w,'NY')
   if 'NY_B' not in found:row.update(status='NO_SETUP');continue
   i,d,z,_=found['NY_B']
   broken=w[i-1]; opening=w[1]; t=w[i][0]+S
   edge=opening[2 if d==1 else 3]
   assert (broken[1]-edge)*d<=0<(broken[4]-edge)*d and (w[i][4]-edge)*d>0
   e=point(z[1] if d==1 else z[0]); structural=point(broken[3 if d==1 else 2])
   bars=[(b[0],*(point(v) for v in b[1:5])) for b in w[1:i+1]]
   level=point(yesterday[2 if d==1 else 3])
   wick=wick_rejection(bars,d,level)
   out_pts,height,passes=margin(bars[0],bars[-2],d)
   row.update(candidate=True,side=d,opening_broker=o,break_broker=broken[0],confirmation_broker=t,prior_level_points=level,box_edge_points=point(edge),entry_points=e,anchor_points=structural,fvg_lo_points=point(z[0]),fvg_hi_points=point(z[1]),wick_excluded=wick,margin_outside_points=out_pts,box_height_points=height,margin_pass=passes)
   qkey=(sym,ds,tr); old=control.get(qkey)
   if sym in SYMBOLS[:2]:
    assert old and (e,structural,t)==(old['entry'],old['structural'],old['confirmed']),qkey
    a=old['test']
    row['source']='published_reference'
    mark=control_mark.get(qkey)
    if mark not in (None,''):row['horizon_R']=float(mark)
   else:
    row['source']='MT5_bid_ask'
    if (e-structural)*d<=0:
     a={'status':'SIN_SEPARACION' if e==structural else 'ANCLA_LADO_INCORRECTO'}
    else:
     rr=span(m,t,t+8*S,S)
     if not rr:a={'status':'M15_HORIZON_MISSING'}
     else:
      if t not in cache:
       q,err=paired(rr,mt5.copy_ticks_range(sym,dt(t),dt(t+8*S),mt5.COPY_TICKS_ALL),t)
       res={'status':err} if err else arm(d,e,structural,5,*q,(t+S)*1000)
       if res['status']=='OPEN':
        ms,bid,ask=q
        res['horizon_R']=float(((bid if d==1 else ask)[-1]-e)*d/res['risk_points'])
       cache[t]=res
      a=cache[t]
   row.update(status=a['status'],stop_points=a.get('sl'),target_points=a.get('tp'))
   if a['status']=='OPEN' and 'horizon_R' in a:row['horizon_R']=a['horizon_R']
   if a['status'] in ('STOP','TP'):row['horizon_R']=-1 if a['status']=='STOP' else 2
  print('FINISHED',sym,dict(Counter(x['status'] for x in out if x['pair']==sym and x['clock']=='principal')),flush=True)

assert all((r['pair'],r['date'],r['clock']) in control for r in out if r['pair'] in SYMBOLS[:2] and r.get('candidate'))
assert sum(r.get('candidate',False) and r['pair'] in SYMBOLS[:2] for r in out)==len(control)
variants=dict(base=lambda r:True,barrido=lambda r:not r['wick_excluded'],margen_25=lambda r:r['margin_pass'],ambas=lambda r:not r['wick_excluded'] and r['margin_pass'])
summary=[]
valid={'NO_EXECUTABLE_TOUCH','STOP','TP','OPEN','SPREAD_DISCARD','AMBIGUOUS_TICK'}
for sym in SYMBOLS:
 for tr in TRACKS:
  pool=[r for r in out if r['pair']==sym and r['clock']==tr]
  candidates=[r for r in pool if r.get('candidate')]
  for name,keep in variants.items():
   k=[r for r in candidates if keep(r)]; ss=Counter(r['status'] for r in k)
   ex=Counter(r['status'] for r in candidates if not keep(r))
   have_open=all('horizon_R' in r for r in k if r['status']=='OPEN')
   summary.append(dict(pair=sym,clock=tr,variant=name,days=len(pool),clock_days=sum(r['offset'] is not None for r in pool),missing_bars=sum(r['status']=='M15_OR_D1_MISSING' for r in pool),candidates=len(candidates),kept=len(k),checked=sum(ss[s] for s in valid),tick_or_geometry_unknown=sum(v for s,v in ss.items() if s not in valid),counts=dict(ss),removed=dict(ex),resolved_R=(2*ss['TP']-ss['STOP']) if ss['TP']+ss['STOP'] else None,horizon_R=round(sum(r.get('horizon_R',0) for r in k),4) if have_open and ss['TP']+ss['STOP']+ss['OPEN'] else None))
for sym,name,s,r in [('EURCAD','base',24,-12.644),('EURCAD','barrido',20,-8.644),('EURCAD','margen_25',22,-12.644),('EURCAD','ambas',18,-8.644)]:
 x=next(q for q in summary if (q['pair'],q['clock'],q['variant'])==(sym,'principal',name))
 assert (x['counts']['STOP'],x['horizon_R'])==(s,r),x
with (DEST/'casos.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,list(dict.fromkeys(k for x in out for k in x)));w.writeheader();w.writerows(out)
(DEST/'resumen.json').write_text(json.dumps(dict(m15=bars_coverage,summary=summary),indent=2),encoding='utf8')
for x in summary:
 if x['clock']=='principal' or x['variant']=='base':print(x,flush=True)

