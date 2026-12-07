"""NY B historical comparison; observe only, no execution API."""
import csv, json, statistics
from collections import Counter
from pathlib import Path
import numpy as np
from ict3_stop_1_vs_5 import mt5, dt, connection, config, paired, arm

def close_arm(side, edge, base, close_price, t, q, fixed=True):
    if base['status'] not in ('TP','STOP','OPEN'):
        return {'status':base['status']}
    ms,bid,ask=q
    close=(t+900)*1000
    x=bid if side==1 else ask
    post=np.flatnonzero(ms>=close)
    if not len(post):return {'status':'MISSING_EXEC_QUOTE'}
    k=int(post[0])
    until=(ms>=base['future_entry_tick']) & (np.arange(len(ms))<=k)
    sl,tp=base['sl'],base['tp']
    early_stop=until & ((x-sl)*side<=0)
    early_tp=until & ((x-tp)*side>=0)
    early=np.flatnonzero(early_stop|early_tp)
    if len(early):
        j=int(early[0])
        if np.any(early_stop&(ms==ms[j])) and np.any(early_tp&(ms==ms[j])):
            return {'status':'AMBIGUOUS_PRE_CLOSE'}
        return {'status':'STOP_BEFORE_ENTRY' if early_stop[j] else 'TARGET_BEFORE_ENTRY'}
    if (close_price-edge)*side<=0:return {'status':'NO_DEFENSE_CLOSE'}
    e=int(ask[k] if side==1 else bid[k])
    risk=(e-sl)*side
    if (tp-e)*side<=0:return {'status':'TARGET_BEFORE_ENTRY'}
    assert risk>0 and ms[k]>=close
    target=tp if fixed else e+side*2*risk
    out=dict(entry=e,entry_tick=int(ms[k]),risk=risk,sl=sl,tp=target)
    st=(x-sl)*side<=0
    tg=(x-target)*side>=0
    ix=np.flatnonzero((st|tg)&(np.arange(len(ms))>k))
    if not len(ix):return dict(out,status='OPEN')
    j=int(ix[0])
    if np.any(st&(ms==ms[j])) and np.any(tg&(ms==ms[j])):return dict(out,status='AMBIGUOUS_TICK')
    return dict(out,status='STOP' if st[j] else 'TP',exit_tick=int(ms[j]),rr=-1 if st[j] else round((target-e)*side/risk,6))

def smoke():
    q=tuple(map(np.array,[[1000,900000,910000],[100,105,122],[101,106,123]]))
    b=dict(status='OPEN',future_entry_tick=1000,sl=95,tp=120)
    assert close_arm(1,102,b,104,0,q)['status']=='TP'
    assert close_arm(1,102,b,102,0,q)['status']=='NO_DEFENSE_CLOSE'
    assert close_arm(1,102,b,104,0,q,False)['status']=='OPEN'
    qq=tuple(map(np.array,[[1000,2000,900000],[100,94,105],[101,95,106]]))
    assert close_arm(1,102,b,104,0,qq)['status']=='STOP_BEFORE_ENTRY'
    qq=tuple(map(np.array,[[1000,2000,900000],[100,120,105],[101,121,106]]))
    assert close_arm(1,102,b,104,0,qq)['status']=='TARGET_BEFORE_ENTRY'
    s=dict(status='OPEN',future_entry_tick=1000,sl=110,tp=80)
    qq=tuple(map(np.array,[[1000,900000,920000],[100,98,78],[101,99,79]]))
    assert close_arm(-1,100,s,99,0,qq)['status']=='TP'

def run():
    smoke()
    site=Path.home()/'Desktop/ICT3-Backtest-Site/dist/referencias.js'
    j=json.loads(site.read_text('utf8').split('=',1)[1].rstrip(';\n'))
    out=Path('reports/ict3_ny_retest_close');out.mkdir(parents=True,exist_ok=True)
    results=[]; cache={}
    setups=[r for r in j['setups'] if r['pattern']=='NY_B']
    with connection(config()):
        for r in setups:
            a=r['test']; sy=r['symbol']; date=r['date']; track=r['track']; t=r['confirmed']; d=r['side']
            row=dict(pair=sy,date=date,track=track,base=a['status'],side=d,fvg_confirm=t,original_entry=r['entry'],sl=a.get('sl'),original_tp=a.get('tp'))
            results.append(row)
            if a['status'] not in ('TP','STOP','OPEN'):
                row.update(fixed=a['status'],new2r=a['status']);continue
            key=(sy,t,r['open'],d,r['entry'],r['structural'])
            if key not in cache:
                bars={b[0]:b for b in j['days'][sy][date]['bars']}
                orig=bars[r['open']]; edge=orig[2] if d==1 else orig[3]
                seq=[bars.get(k) for k in range(t,t+7200,900)]
                if None in seq: raise ValueError((key,'missing bars'))
                br=[(b[0],*(p/100000 for p in b[1:5])) for b in seq]
                q,err=paired(br,mt5.copy_ticks_range(sy,dt(t),dt(t+7200),mt5.COPY_TICKS_ALL),t)
                if err:cache[key]=None,None,err
                else:
                    re=arm(d,r['entry'],r['structural'],5,*q,(t+900)*1000)
                    assert re==a,(key,re,a)
                    f=close_arm(d,edge,a,seq[0][4],t,q)
                    n=close_arm(d,edge,a,seq[0][4],t,q,False)
                    cache[key]=f,n,None
            f,n,err=cache[key]
            if err:
                row.update(fixed='UNVERIFIED',new2r='UNVERIFIED',error=err);continue
            row.update(fixed=f['status'],new2r=n['status'],close_entry=f.get('entry'),close_entry_tick=f.get('entry_tick'),fixed_rr=f.get('rr'),new2r_tp=n.get('tp'),new2r_rr=n.get('rr'))
    with (out/'casos.csv').open('w',newline='',encoding='utf-8-sig') as h:
        keys=list(dict.fromkeys(k for r in results for k in r))
        w=csv.DictWriter(h,keys);w.writeheader();w.writerows(results)
    allstats=[]
    for tr in ('principal','seasonal','fixed2'):
      for sy in ('EURCAD','EURUSD'):
        rs=[x for x in results if x['track']==tr and x['pair']==sy]
        cohort=[x for x in rs if x['base'] in ('STOP','TP','OPEN')]
        tally={v:dict(Counter(x[v] for x in rs)) for v in ('base','fixed','new2r')}
        crosses={v:{f'{a}->{b}':c for (a,b),c in Counter((x['base'],x[v]) for x in cohort).items()} for v in ('fixed','new2r')}
        stat=dict(track=tr,pair=sy,cases=len(rs),fills=len(cohort),tally=tally,transitions=crosses)
        stat['resolved_r_excludes_open']={v:round(sum((2 if x[v]=='TP' else -1) if v=='base' else x[v+'_rr'] for x in cohort if x[v] in ('STOP','TP')),5) for v in ('base','fixed','new2r')}
        ent=[(x['close_entry']-x['original_entry'])*x['side']/10 for x in cohort if x.get('close_entry') is not None]
        stat['median_close_entry_price_penalty_pips']=statistics.median(ent) if ent else None
        allstats.append(stat); print(json.dumps(stat),flush=True)
    (out/'resumen.json').write_text(json.dumps(allstats,indent=2),encoding='utf8')
if __name__=='__main__': run()

