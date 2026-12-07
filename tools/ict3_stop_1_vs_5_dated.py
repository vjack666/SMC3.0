"""Promote dated direct clock evidence without recomputing tick outcomes, only on matching offsets."""
import json, csv
from ict3_stop_1_vs_5 import OUT, P, roll
from eurusd_stoch_london_ny import dated_evidence
def run():
    ev=dated_evidence()
    totals=[]
    for sym in ('EURCAD','EURUSD'):
        p=OUT/(sym+'.json')
        rows=json.loads(p.read_text(encoding='utf8'))
        by={(r['date'],r['track'],r['pattern']):r for r in rows}
        for r in rows:
            if r['date'] not in ev:continue
            off,source=ev[r['date']]
            replacement=by[r['date'],'seasonal',r['pattern']]
            assert replacement['offset']==off, (sym,r['date'],off,replacement['offset'])
            if r['status']=='CLOCK_UNKNOWN':
                r.update(replacement,track='principal')
            assert r['offset']==off
            r.update(offset_evidence='DATED_MT5_SNAPSHOT',offset_source=source)
        p.write_text(json.dumps(rows,separators=(',',':')),encoding='utf8')
        totals.extend(rows)
    agg=roll(totals)
    (OUT/'summary.json').write_text(json.dumps(agg,indent=2),encoding='utf8')
    with (OUT/'cases.csv').open('w',newline='',encoding='utf-8-sig') as f:
        keys=['date','symbol','track','pattern','offset','offset_evidence','status','side','entry','anchor','visual_retest','pre_sweep','pdh','pdl','stop_1','result_1','stop_5','result_5']
        wr=csv.DictWriter(f,keys,extrasaction='ignore');wr.writeheader()
        for r in totals:
            v=dict(r)
            for n,a in r.get('arms',{}).items():v['stop_'+n]=a['sl']/P;v['result_'+n]=a['status']
            for key in ('entry','anchor'):
                if key in v:v[key]/=P
            wr.writerow(v)
    specp=OUT/'protocol.json'
    spec=json.loads(specp.read_text(encoding='utf8'))
    spec['clock']='Principal: dated independent EURUSD H1 alignment plus four dated direct MT5 reports (2026-11-23 to 26). EURCAD shares that broker clock. Sensitivities use dated evidence where available; otherwise +2/+3 NY DST or fixed +2. No pooling.'
    specp.write_text(json.dumps(spec,indent=2,ensure_ascii=False),encoding='utf8')
    for t in ('principal','seasonal','fixed2'):
        aa=[a for a in agg if a['track']==t]
        print(t,'rows',sum(a['total'] for a in aa),'paired',sum(a['paired'] for a in aa))
        for a in aa:
            print(a['symbol'],a['pattern'],a['coverage'],a['one'],a['five'],{k:v for k,v in a['transitions'].items() if len(set(k.split(' -> ')))>1})
if __name__=='__main__':run()
