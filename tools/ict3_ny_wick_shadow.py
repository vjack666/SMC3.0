"""NY B shadow-only: exclude pre-confirmation wick rejection at prior-day level.
Uses the same baseline candidate IDs, with no new limit/fill/stop/TP assumptions.
The historical date split is a stability check, NOT an untouched holdout.
"""
import csv,json
from collections import Counter
from pathlib import Path

def wick_rejection(bars, direction, level):
    if any((b[4]-level)*direction>0 for b in bars):
        return False
    return any((b[2 if direction==1 else 3]-level)*direction>0 for b in bars)

def run():
    assert wick_rejection([(0,100,105,95,100)],1,103)
    assert wick_rejection([(0,100,105,95,100)],-1,97)
    assert not wick_rejection([(0,100,105,95,104),(1,104,104,99,100)],1,103)
    assert not wick_rejection([(0,100,105,95,100)],1,105)
    p=Path.home()/'Desktop/ICT3-Backtest-Site/dist/referencias.js'
    j=json.loads(p.read_text('utf8').split('=',1)[1].rstrip(';\n'))
    base=Path('reports/ict3_ny_prior_day')
    rs=list(csv.DictReader((base/'casos.csv').open(encoding='utf-8-sig')))
    assert len(rs)==len({(x['pair'],x['track'],x['date']) for x in rs})
    out=[]
    for r in rs:
        d=int(r['side']); t=int(r['confirm']); o=int(r['opening'])
        day=j['days'][r['pair']][r['date']]
        b=[b for b in day['bars'] if o<=b[0]<t]
        assert [x[0] for x in b]==list(range(o,t,900))
        missing=not r['prev_level']
        flag=not missing and wick_rejection(b,d,int(r['prev_level']))
        assert not flag or r['group']=='BOX_ONLY'
        row=dict(r,would_exclude=flag,shadow_status='SKIP_WICK_REJECTION' if flag else r['status'])
        if r['mark_r']: row['shadow_mark_r']=0.0 if flag else float(r['mark_r'])
        out.append(row)
    def summarize(x):
        old=Counter(r['status'] for r in x)
        excluded=[r for r in x if r['would_exclude']]
        removed=Counter(r['status'] for r in excluded)
        remaining=Counter(r['status'] for r in x if not r['would_exclude'])
        old_r=[float(r['mark_r']) for r in x if r['mark_r']]
        return dict(candidates=len(x),base=dict(old),removed=dict(removed),remaining=dict(remaining),
                    removed_tps=[r['date'] for r in excluded if r['status']=='TP'],
                    removed_stops=[r['date'] for r in excluded if r['status']=='STOP'],
                    base_horizon_R=round(sum(old_r),4) if old_r else None,
                    shadow_horizon_R=round(sum(r.get('shadow_mark_r',0) for r in x),4) if old_r else None)
    stats={}
    for pair in ('EURCAD','EURUSD'):
      for track in ('principal','seasonal','fixed2'):
        x=[r for r in out if (r['pair'],r['track'])==(pair,track)]
        for phase,q in [('all',x),('before_2025-07-01',[r for r in x if r['date']<'2025-07-01']),('from_2025-07-01',[r for r in x if r['date']>='2025-07-01'])]:
            k=f'{pair}/{track}/{phase}'; stats[k]=summarize(q)
            if phase=='all' or (pair,track)==('EURCAD','principal'): print(k,json.dumps(stats[k]),flush=True)
    with (base/'filtro_sombra_rechazo.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,list(dict.fromkeys(k for r in out for k in r))); w.writeheader(); w.writerows(out)
    (base/'filtro_sombra_rechazo.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
if __name__=='__main__':run()

