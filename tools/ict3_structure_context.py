"""Closed-only ICT3 structural tags for replay. Does not alter entries or live settings."""
from pathlib import Path
from datetime import datetime, timezone
from functools import lru_cache
from collections import Counter, defaultdict
import json,sys,bisect,hashlib,csv,shutil
import pandas as pd
from concurrent.futures import ProcessPoolExecutor
from ict3_stop_1_vs_5 import mt5
from diario import connection, config
from ict import SOURCE, REVISION, closed_frame, BAR_COUNT, MIN_HISTORY
sys.path.insert(0,str(SOURCE))
from engine.bos import detect_market_structure
from engine.plan import _bias_from_frame
from engine.daily_motor import _direction_from_stack, DailyMotorConfig
from engine.mtf_navigation import StructureBias, _regime_from_structure
from engine.Wyckoff.phases import classify_phase

TFS=('D1','H4','H1')
def get_frames(symbol):
    lo=datetime(2022,8,1,tzinfo=timezone.utc); hi=datetime(2026,11,28,tzinfo=timezone.utc)
    with connection(config()):
        out={}
        for tf in TFS:
            rates=mt5.copy_rates_range(symbol,getattr(mt5,'TIMEFRAME_'+tf),lo,hi)
            if rates is None or not len(rates):raise RuntimeError((symbol,tf,mt5.last_error()))
            vals=sorted({(int(r['time']),*[float(r[f]) for f in ('open','high','low','close')]) for r in rates})
            if len({v[0] for v in vals})!=len(vals):raise ValueError('Conflicting broker bars')
            out[tf]=closed_frame(vals,tf)
    return out

def calc_layer(frame,idx):
    if idx<MIN_HISTORY:return None
    f=frame.iloc[max(0,idx-BAR_COUNT):idx].copy().reset_index(drop=True)
    ann=detect_market_structure(f).frame
    tr=_bias_from_frame(ann,f.time.iloc[-1])
    phase=classify_phase(ann).value
    bias={'BULLISH':StructureBias.BULLISH,'BEARISH':StructureBias.BEARISH}.get(tr,StructureBias.UNKNOWN)
    last=f.tail(50)
    r=_regime_from_structure(bias,float(last.high.max()),float(last.low.min()),float(last.close.iloc[-1])).value
    return [tr,r,phase,int(f.closed.iloc[-1]),len(f)]
def set_worker(f):
    global worker_frames
    worker_frames=f
def calculate(key):
    tf,idx=key
    return calc_layer(worker_frames[tf],idx)
def make_reader(frames,targets=None):
    close={k:v.closed.tolist() for k,v in frames.items()}
    def ids(t):return [(tf,bisect.bisect_right(close[tf],t)) for tf in TFS]
    pre={}
    if targets:
        keys=sorted({key for t in targets for key in ids(t)})
        print('Cortes por marco',len(keys),flush=True)
        with ProcessPoolExecutor(max_workers=6,initializer=set_worker,initargs=(frames,)) as pool:
            for i,(key,val) in enumerate(zip(keys,pool.map(calculate,keys,chunksize=5)),1):
                pre[key]=val
                if i%250==0:print(i,'/',len(keys),'capas',flush=True)
    @lru_cache(maxsize=None)
    def layer(tf,idx):
        return pre[(tf,idx)] if (tf,idx) in pre else calc_layer(frames[tf],idx)
    def read(t):
        lv=[layer(tf,idx) for tf,idx in ids(t)]
        if any(x is None for x in lv):return None
        assert all(x[3]<=t for x in lv)
        dr=_direction_from_stack({tf:{'trend':x[0]} for tf,x in zip(TFS,lv)},DailyMotorConfig())
        return [dr,*lv]
    return read

def status(r):
    x=r['arms'].get('5') if r['pattern']=='LONDON' else r['test']
    return (x or {}).get('status',r['status'])

def run(dst,dest):
    p=dst/'referencias.js'; original=p.read_bytes()
    d=json.loads(original.decode('utf8').removeprefix('window.ICT_REPLAY=').removesuffix(';'))
    via={}
    for sym,days in d['days'].items():
        f=get_frames(sym)
        shots=set()
        for ds,day in days.items():
            for c in day['clocks'].values():shots.update(c[1:3])
        shots.update(r['confirmed'] for r in d['setups'] if sym==r['symbol'])
        # Prefix invariance: compare directly against a reader physically unable to see future rows.
        ordered=sorted(shots)
        read=make_reader(f,ordered)
        for t in [ordered[0],ordered[len(ordered)//2],ordered[-1]]:
            prefix={k:x.loc[x.closed<=t].copy() for k,x in f.items()}
            assert make_reader(prefix)(t)==read(t)
        via[sym]={}
        for i,t in enumerate(ordered,1):
            via[sym][str(t)]=read(t)
            if i%250==0:print(sym,i,'/',len(ordered),flush=True)
        print(sym,len(ordered),'snapshots;',sum(v is None for v in via[sym].values()),'unknown',flush=True)
    gr=defaultdict(Counter)
    dest.mkdir(exist_ok=True)
    for r in d['setups']:
        a=via[r['symbol']][str(r['open'])]; b=via[r['symbol']][str(r['confirmed'])]
        dr=b[0] if b else 0
        relation='A favor' if dr==r['side'] else 'En contra' if dr==-r['side'] else 'Indeterminado'
        head=[r['symbol'],r['track'],r['pattern'],relation]
        for axis,key in [('Alineación',relation),('Fase H1 Wyckoff',b[3][2] if b else 'UNKNOWN'),('Régimen H1 ICT',b[3][1] if b else 'UNKNOWN')]:
            gr[(*head[:3],axis,key)][status(r)]+=1
    grouped=[[*key,dict(cnt)] for key,cnt in sorted(gr.items())]
    assert sum(sum(row[-1].values()) for row in grouped if row[3]=='Alineación')==len(d['setups'])
    blob={'revision':REVISION,'snapshots':via,'groups':grouped}
    (dst/'estructura.js').write_text('window.ICT_CONTEXT='+json.dumps(blob,separators=(',',':'),ensure_ascii=True)+';',encoding='utf8')
    (dest/'structure.json').write_text(json.dumps(blob,ensure_ascii=False),encoding='utf8')
    with (dst/'contexto-resultados.csv').open('w',newline='',encoding='utf-8-sig') as fc:
        w=csv.writer(fc);w.writerow(['par','horario','modelo','eje','grupo','resultado','casos'])
        for *key,counts in grouped:
            for result,count in counts.items():w.writerow([*key,result,count])
    for row in grouped:
        if row[:4]==['EURCAD','principal','NY_B','Alineación']:print(row,flush=True)
    assert p.read_bytes()==original
    assert hashlib.sha256(original).hexdigest()=='79258902ff9a8d06a3dda48c1b245e5bb6a4dd6bd26fa96143e96a7a8b612442'
    print('PASS: estructura only; original backtest and prices unchanged',flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),Path('reports/ict3_structure_context'))
