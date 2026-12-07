import csv,json,statistics as st
import numpy as np
from pathlib import Path
from collections import Counter
from ict3_stop_1_vs_5 import mt5,dt,connection,config,paired,arm

def second(d,e,sl,tp,close,t,q):
 ms,bid,ask=q
 sidein=ask if d==1 else bid
 sideout=bid if d==1 else ask
 events=np.flatnonzero((ms>=t)&(((sidein-e)*d<=0)|((sideout-sl)*d<=0)|((sideout-tp)*d>=0)))
 for i in events:
  if (sideout[i]-sl)*d<=0:return 'STOP_BEFORE_SECOND',None,None
  if (sideout[i]-tp)*d>=0:return 'TARGET_BEFORE_SECOND',None,None
  assert (sidein[i]-e)*d<=0
  ix=np.flatnonzero((np.arange(len(ms))>i)&(((sideout-sl)*d<=0)|((sideout-tp)*d>=0)))
  if not len(ix):return 'OPEN',int(ms[i]),int(sideout[-1])
  j=ix[0]; same=ms==ms[j]
  if np.any((sideout[same]-sl)*d<=0) and np.any((sideout[same]-tp)*d>=0):return 'AMBIGUOUS',int(ms[i]),None
  return ('STOP',int(ms[i]),sl) if (sideout[j]-sl)*d<=0 else ('TP',int(ms[i]),tp)
 return 'NO_SECOND_TOUCH',None,None

p=Path.home()/'Desktop/ICT3-Backtest-Site/dist/referencias.js'
j=json.loads(p.read_text('utf8').split('=',1)[1].rstrip(';\n'))
parent=Path('reports/ict3_ny_retest_close')
old={(r['date'],r['pair']):r for r in csv.DictReader((parent/'casos.csv').open(encoding='utf-8-sig')) if r['track']=='principal'}
result=[]
with connection(config()):
 for r in j['setups']:
  if (r['symbol'],r['track'],r['pattern'])!=('EURCAD','principal','NY_B'):continue
  a=r['test']; d=r['side']; t=r['confirmed']; e=r['entry']
  o=old[r['date'],'EURCAD']
  assert a['status']==o['base']
  row=dict(date=r['date'],side=d,base=a['status'],close_market=o['fixed'],second=a['status'])
  result.append(row)
  if a['status'] not in ('STOP','TP','OPEN'):continue
  bars={b[0]:b for b in j['days']['EURCAD'][r['date']]['bars']}
  rr=[(b[0],*(u/100000 for u in b[1:5])) for b in (bars[k] for k in range(t,t+7200,900))]
  q,err=paired(rr,mt5.copy_ticks_range('EURCAD',dt(t),dt(t+7200),mt5.COPY_TICKS_ALL),t)
  assert not err and arm(d,e,r['structural'],5,*q,(t+900)*1000)==a
  ms,bid,ask=q; x=bid if d==1 else ask; sl=a['sl']; tp=a['tp']; risk=(e-sl)*d
  closing=(t+900)*1000
  entry=a['future_entry_tick']; last=a.get('exit_tick',int(ms[-1]))
  seg=x[(ms>=entry)&(ms<=last)]
  assert len(seg)
  base_exit=sl if a['status']=='STOP' else tp if a['status']=='TP' else int(x[-1])
  row.update(mfe_r=float(np.max((seg-e)*d))/risk,base_mark=(base_exit-e)*d/risk,base_pips=(base_exit-e)*d/10,
             later_original_tp=bool(np.any((ms>last)&((x-tp)*d>=0))),original_risk_pips=risk/10)
  status=o['fixed']
  if status in ('TP','STOP','OPEN'):
   ce=int(o['close_entry']); cx=sl if status=='STOP' else tp if status=='TP' else int(x[-1])
   row.update(close_mark=(cx-ce)*d/risk,close_pips=(cx-ce)*d/10)
   s,fill,z=second(d,e,sl,tp,bars[t][4],closing,q)
   row.update(second=s,second_fill=fill,second_mark=None if z is None else (z-e)*d/risk,second_pips=None if z is None else (z-e)*d/10)
  else:row.update(second=status)
xs=[r for r in result if 'mfe_r' in r]
ss=[r for r in xs if r['base']=='STOP']
print('cases',len(result),'cohort',len(xs),'stops_mfe',sum(r['mfe_r']<.5 for r in ss),sum(r['mfe_r']>=1 for r in ss),'median',st.median(r['mfe_r'] for r in ss))
print('four_quadrants',dict(Counter((r['mfe_r']>=1,r['later_original_tp']) for r in ss)))
print('second',dict(Counter(r['second'] for r in result)))
print('transitions',dict(Counter(r['base']+'->'+r['second'] for r in xs)))
print('horizon', {k:round(sum((r.get(k) or 0) for r in xs),4) for k in ['base_mark','base_pips','close_mark','close_pips','second_mark','second_pips']})
for k in ['base','close_market','second']:print(k,[r['date'] for r in xs if r[k]=='TP'])
with (parent/'diagnostico_segundo_toque.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,list(dict.fromkeys(k for r in result for k in r)));w.writeheader();w.writerows(result)

