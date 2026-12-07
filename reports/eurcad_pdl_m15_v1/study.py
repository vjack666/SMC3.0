"""EURCAD PDL one-hour study v1. Research only. No orders, payouts or ATR."""
from __future__ import annotations
import sys,json,csv,hashlib
from pathlib import Path
from collections import Counter
from datetime import datetime,timezone,date
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path.cwd()/'tools/london_ny'))
import d1_references_review as d
OUT=Path('reports/eurcad_pdl_m15_v1')
KEYS=('open','high','low','close')
PIP=10
def ts(s):return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
def label(t):return datetime.fromtimestamp(t,timezone.utc).date().isoformat()
def prices(x):return tuple(int(round(float(x[k])*100000)) for k in KEYS)
def digest(obj):return hashlib.sha256(json.dumps(obj,separators=(',',':'),sort_keys=True).encode()).hexdigest()

def classify(v,p):
 n=next((i for i,x in enumerate(v) if x[2]<p),None)
 if v[0][0]<p:return 'OPEN_BELOW',n
 if n is None:return 'NO_PIERCE',None
 if n+4>=len(v)-1:return 'LATE_FIRST_PIERCE',n
 return 'ELIGIBLE',n

def depth(w,p):
 j=next((i for i,x in enumerate(w) if x[3]<p),None)
 up=next((i for i,x in enumerate(w) if j is not None and i>j and x[3]>p),None)
 ret=any(j is not None and i>j and (up is None or i<up) and x[0]<p<=x[1] and x[3]<=p for i,x in enumerate(w))
 lost=any(up is not None and i>up and x[3]<p for i,x in enumerate(w))
 return [j is not None,sum(x[3]<p for x in w),up is not None,ret,lost,(p-min(x[2] for x in w))/PIP],j,up

def select_z(zones,t,p,hist):
 def dist(q):
  lo,hi=[round(q[k]*100000) for k in ('low','high')]
  return max(lo-p,p-hi,0)
 zz={}
 for kind in ('FVG','OB'):
  cand=[q for q in zones if q['type']==kind and d.active(q,t)]
  if not cand:continue
  z=min(cand,key=lambda q:(dist(q),-q['known_at'],q['id']))
  lo,hi=[round(z[k]*100000) for k in ('low','high')]
  prior=[r for a,r in hist.items() if z['known_at']<=a<t]
  visits=sum(r[2]<=hi and r[1]>=lo for r in prior)
  zz[kind]=dict(lo=lo,hi=hi,known=z['known_at'],visits=visits,side=z['direction'],dist=dist(z),id=z['id'])
 return zz

def zone_features(z,p,w):
 if z is None:return [0,0,0,0,0,0]
 a,b=z['lo'],z['hi']
 return [1,p>=a and p<=b, min(z['dist']/PIP,100),z['side'],z['visits']==0,any(x[2]<=b and x[1]>=a for x in w)]

def tests():
 v=[(101,103,100,101)]*8
 assert classify(v,100)==('NO_PIERCE',None)
 assert classify([(99,103,98,101)]+v,100)[0]=='OPEN_BELOW'
 assert classify(v+[(101,103,99,99)],100)[0]=='LATE_FIRST_PIERCE'
 q=[(101,102,98,99),(99,101,97,98),(98,102,98,101),(101,103,98,99),(99,101,99,100)]
 assert classify(q,100)==('LATE_FIRST_PIERCE',0)
 assert classify(q+[(100,101,100,100)],100)==('ELIGIBLE',0)
 assert depth(q,100)[0]==[True,3,True,True,True,.3]
 assert zone_features(dict(lo=97,hi=100,dist=0,side=1,visits=0),100,q)==[1,True,0,1,True,True]
 assert classify(q+[(100,101,90,90)]*3,100)==classify(q+[(100,101,100,100)],100)
tests()

def partition(s):
 if s>='2026-11-11':return 'seen_november'
 if '2026-06-01'<=s<='2026-06-12':return 'visual'
 if s>='2026-07-01':return 'confirm'
 if s>='2025-07-01':return 'check'
 return 'development'

def gather():
 _,bars=d.load_d1()
 z=d.catalog(bars)
 if not d.mt5.initialize():raise RuntimeError(d.mt5.last_error())
 try:
  rr=d.mt5.copy_rates_range('EURCAD',d.mt5.TIMEFRAME_M15,ts('2024-01-01'),datetime.fromtimestamp(d.CUTOFF,timezone.utc))
  if rr is None or not len(rr):raise RuntimeError(d.mt5.last_error())
 finally:d.mt5.shutdown()
 m={}
 for u in rr:
  t=int(u['time']); p=prices(u)
  if t in m and m[t]!=p:raise RuntimeError('Conflicting M15 duplicate')
  if t+900<=d.CUTOFF:m[t]=p
 hist={b['time']:prices(b) for b in bars}
 out=[]; visual=[]
 for i,b in enumerate(bars):
  t=b['time']; s=label(t); this=hist[t]
  row=dict(date=s,split=partition(s),m15_count=0,reason='',pdl=None,y=None)
  out.append(row)
  if not i:row['reason']='NO_PRIOR_D1';continue
  p=hist[bars[i-1]['time']][2]; row['pdl']=p
  part=[m.get(t+j*900) for j in range(96)]
  row['m15_count']=sum(x is not None for x in part)
  if row['m15_count']!=96:row['reason']='M15_MISSING';continue
  if (part[0][0],max(x[1] for x in part),min(x[2] for x in part),part[-1][3])!=this:
   row['reason']='OHLC_MISMATCH';continue
  reason,k=classify(part,p); row['reason']=reason
  row['y']=int(this[3]>p)-int(this[3]<p)
  if row['split']=='visual':
   zz=select_z(z,t,p,hist)
   visual.append(dict(date=s,reason=reason,pdl=p,zones=zz,v=part,first=k))
  if reason!='ELIGIBLE':continue
  window=part[k:k+5]
  fs,j,up=depth(window,p); end=int(window[-1][3]>p)-int(window[-1][3]<p)
  zz=select_z(z,t,p,hist)
  row.update(first=k,end=k+4,last=end,sequence=fs,zones=zone_features(zz.get('FVG'),p,window)+zone_features(zz.get('OB'),p,window), first_close=j,first_recovery=up)
 return out,visual,dict(D1=len(bars),M15=len(m),M15_first=label(min(m)),M15_last=label(max(m)),D1_first=label(bars[0]['time']),D1_last=label(bars[-1]['time']),input_hash=digest([hist,m]))

def sigmoid(v):return 1/(1+np.exp(-np.clip(v,-40,40)))
def X(rows,mode):
 return np.array([[r['last']]+(r['sequence'] if mode>=1 else [])+(r['zones'] if mode>=2 else []) for r in rows],float)
def fit(rows,mode):
 a=X(rows,mode)
 mean=a.mean(0); scale=np.where(a.std(0)>1e-9,a.std(0),1)
 x=np.column_stack((np.ones(len(a)),(a-mean)/scale)); y=np.array([r['y']<0 for r in rows],float)
 penalty=np.eye(x.shape[1])*2; penalty[0,0]=0
 b=np.zeros(x.shape[1])
 for _ in range(40):
  p=sigmoid(x@b); w=np.maximum(p*(1-p),1e-6)
  step=np.linalg.solve(x.T@(x*w[:,None])+penalty,x.T@(p-y)+penalty@b)
  b-=step
  if np.linalg.norm(step)<1e-8:break
 return mean,scale,b

def predict(rows,mode,model):
 mean,scale,beta=model
 return sigmoid(np.column_stack((np.ones(len(rows)),(X(rows,mode)-mean)/scale))@beta)
def result(dic,y):
 pred=dic>=.5
 return dict(brier=float(np.mean((dic-y)**2)),accuracy=float(np.mean(pred==y)),
   tp=int(sum(pred & y)),tn=int(sum((~pred)&(~y))),fp=int(sum(pred&(~y))),fn=int(sum((~pred)&y)))
def boot(rows,delta):
 bins={}
 for j,r in enumerate(rows):
  day=date.fromisoformat(r['date']); iso=day.isocalendar()
  bins.setdefault((iso.year,iso.week),[]).append(j)
 vals=list(bins.values()); rng=np.random.default_rng(721)
 reps=[float(np.mean(delta[np.concatenate([vals[i] for i in rng.integers(0,len(vals),len(vals))])])) for _ in range(2000)]
 return [float(x) for x in np.quantile(reps,[.025,.975])]

def analyze(rows,raw):
 blocks={}
 eligible=[r for r in rows if r['reason']=='ELIGIBLE' and r['y']!=0]
 train=[r for r in eligible if r['split']=='development']
 assert len(train)>25 and len({r['y'] for r in train})==2
 models=[fit(train,i) for i in range(3)]
 for group in ('development','check','confirm','visual','seen_november'):
  rr=[r for r in eligible if r['split']==group]
  if not rr:continue
  y=np.asarray([r['y']<0 for r in rr])
  probs=[predict(rr,i,m) for i,m in enumerate(models)]
  pbase,pseq,pz=probs
  scores=[result(p,y) for p in probs]; baseerr=(pbase-y)**2
  def compare(a,b):
   delta=(a-y)**2-(b-y)**2
   return {'delta_brier':float(delta.mean()),'ci95_week_cluster':boot(rr,delta)}
  counts=Counter((r['last'],r['y']) for r in rr)
  for row,pp in zip(rr,np.column_stack(tuple(probs))):row['p_below']=[round(float(v),8) for v in pp]
  blocks[group]=dict(n=len(rr),below=int(y.sum()),above=int((~y).sum()),from_date=rr[0]['date'],to_date=rr[-1]['date'],scores=scores,
       sequence_vs_base=compare(pseq,pbase),zones_vs_sequence=compare(pz,pseq),
       last_by_close={str(k):v for k,v in sorted(counts.items())},baseline_always_above_accuracy=float((~y).mean()),
       direct_sign_accuracy=float(np.mean([(r['last']==r['y']) for r in rr])),ties_in_hour=sum(r['last']==0 for r in rr))
 return dict(source=raw,counts=dict(Counter(r['reason'] for r in rows)),ties=sum(r['reason']=='ELIGIBLE' and r['y']==0 for r in rows),by_split={g:dict(Counter(r['reason'] for r in rows if r['split']==g)) for g in sorted({r['split'] for r in rows})},blocks=blocks)

if __name__=='__main__':
 rows,visual,raw=gather()
 report=analyze(rows,raw)
 (OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 (OUT/'visual_cases.json').write_text(json.dumps(visual,separators=(',',':')),encoding='utf-8')
 cols=sorted({k for r in rows for k in r})
 with (OUT/'sessions.csv').open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,cols);w.writeheader();w.writerows(rows)
 print(json.dumps(report))



