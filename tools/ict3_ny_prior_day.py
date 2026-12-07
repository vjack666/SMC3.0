"""Retrospective NY_B attribution, no live changes."""
import csv,json,statistics as stat
from collections import Counter,defaultdict
from pathlib import Path

def classify(d,p,prior,session,first_broken):
 edge=first_broken
 if (session[-1][4]-p)*d>0:
  if any((b[4]-p)*d>0 for b in prior) or (session[0][1]-p)*d>0:
   k='ALREADY_BEYOND_TODAY'
  elif any((b[1]-p)*d<=0 and (b[4]-p)*d>0 for b in session):
   k='NEW_BODY_BREAK'
  else:k='BEYOND_WITHOUT_BODY_CROSS'
 else:k='BOX_ONLY'
 return k,abs(edge-p)<=5

def smoke():
 assert classify(1,100,[],[(0,99,103,97,101)],98)==('NEW_BODY_BREAK',True)
 assert classify(-1,100,[(1,105,106,97,99)],[(2,101,101,94,99)],90)==('ALREADY_BEYOND_TODAY',False)
 assert classify(1,100,[],[(0,95,103,94,99)],94)==('BOX_ONLY',False)
 assert classify(-1,100,[],[(0,98,101,93,94)],106)==('ALREADY_BEYOND_TODAY',False)

def wilson(k,n):
 if not n:return None
 z=1.95996398454
 p=k/n; m=1+z*z/n
 c=(p+z*z/(2*n))/m
 h=z*((p*(1-p)/n+z*z/(4*n*n))**.5)/m
 return [round(c-h,4),round(c+h,4)]

def run():
 smoke()
 p=Path.home()/'Desktop/ICT3-Backtest-Site/dist/referencias.js'
 j=json.loads(p.read_text('utf8').split('=',1)[1].rstrip(';\n'))
 src=Path('reports/ict3_ny_retest_close')
 diagnostic={r['date']:r for r in csv.DictReader((src/'diagnostico_segundo_toque.csv').open(encoding='utf-8-sig'))}
 setups=[r for r in j['setups'] if r['pattern']=='NY_B']
 result=[]
 for r in setups:
  d=r['side']; t=r['confirmed']; start=r['open']; sym=r['symbol']; track=r['track']
  day=j['days'][sym][r['date']]
  a=r['test']; row=dict(pair=sym,date=r['date'],track=track,side=d,status=a['status'],confirm=t,opening=start,box_break=r['breakCandle'])
  result.append(row)
  prev=day['prev']
  if not prev or any(x is None for x in prev): row.update(group='NO_PREVIOUS_DAY');continue
  level=prev[0 if d==1 else 1]
  b={b[0]:b for b in day['bars']}
  s=[b[x] for x in range(start,t,900)]
  assert s[-1][0]+900==t and len(s)>=3
  edge=s[0][2 if d==1 else 3]
  prior=[v for k,v in b.items() if k<start]
  group,near=classify(d,level,prior,s,edge)
  beyond=group!='BOX_ONLY'
  ahead=(level-r['entry'])*d
  target=a.get('tp')
  if not target:
   risk=(r['entry']-r['structural'])*d+5
   target=r['entry']+2*d*risk
  barrier='AHEAD_BEFORE_OR_AT_TARGET' if ahead>0 and (target-level)*d>=0 else 'AHEAD_AFTER_TARGET' if ahead>0 else 'AT_OR_BEHIND_ENTRY'
  row.update(group=group,beyond=beyond,box_edge=edge,prev_level=level,near_5points=near,barrier=barrier,
             gap_box_to_prev_pips=(level-edge)*d/10,entry_to_prev_pips=ahead/10,
             close_beyond_at_break=(b[r['breakCandle']][4]-level)*d>0,
             close_beyond_at_confirmation=(s[-1][4]-level)*d>0)
  if sym=='EURCAD' and track=='principal' and a['status'] in ('TP','STOP','OPEN'):
   audit=diagnostic[r['date']]
   assert audit['base']==a['status']
   row.update(mark_r=float(audit['base_mark']),mfe_r=float(audit['mfe_r']))
 out=Path('reports/ict3_ny_prior_day');out.mkdir(parents=True,exist_ok=True)
 with (out/'casos.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in result for k in r)));w.writeheader();w.writerows(result)
 export=[]
 for track in ('principal','seasonal','fixed2'):
  for sy in ('EURCAD','EURUSD'):
   rs=[x for x in result if x['track']==track and x['pair']==sy]
   for metric in ('group','beyond','near_5points','barrier','close_beyond_at_break'):
    props=defaultdict(list)
    for r in rs:props[str(r.get(metric,'UNKNOWN'))].append(r)
    for g,xs in props.items():
     c=Counter(x['status'] for x in xs)
     n=c['TP']+c['STOP']
     y=dict(track=track,pair=sy,metric=metric,group=g,cases=len(xs),counts=dict(c),resolved=n,win_ci95=wilson(c['TP'],n))
     if any('mark_r' in x for x in xs):
      y['marked_r']=round(sum(x.get('mark_r',0) for x in xs),3)
      y['mfe_stop_median_r']=stat.median([x['mfe_r'] for x in xs if x['status']=='STOP']) if c['STOP'] else None
     export.append(y)
     if (track=='principal' and sy=='EURCAD') or metric=='beyond':print(json.dumps(y),flush=True)
 (out/'resumen.json').write_text(json.dumps(export,indent=2),encoding='utf8')
if __name__=='__main__':run()

