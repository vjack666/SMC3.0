"""Export closed MT5 bars and replay data, no order calls or account fields."""
import json,sys
from pathlib import Path
from ict3_stop_1_vs_5 import OUT, load_bars, opening_schedule, stamp, point, stoch, S, P
from diario import config, connection
from datetime import date
import re
def run(dest):
    raw=(OUT/'replay.html').read_text(encoding='utf8')
    setups=json.loads(re.search(r'<script type="application/json" id="payload">(.*?)</script>',raw,re.S)[1])
    setups=[{k:v for k,v in x.items() if k!='bars'} for x in setups]
    assert len(setups)==2320
    data={}
    tracks=('principal','seasonal','fixed2')
    names=('LONDON','NY_A','NY_B')
    for symbol in ('EURCAD','EURUSD'):
        reference=json.loads((OUT/(symbol+'.json')).read_text(encoding='utf8'))
        index={(r['date'],r['track'],r['pattern']):r for r in reference}
        with connection(config()):
            m=load_bars(symbol,'M15')
            daily=load_bars(symbol,'D1')
        osc=stoch(list(m.values()))
        prior={b:daily[a] for a,b in zip(list(daily),list(daily)[1:])}
        data[symbol]={}
        for ds in sorted({r['date'] for r in reference}):
            mid=stamp(date.fromisoformat(ds)); d1=prior.get(mid)
            b=[[row[0],*[point(v) for v in row[1:5]],*[None if v is None else round(v,2) for v in osc[row[0]][:2]]] for t in range(mid,mid+86400,S) if (row:=m.get(t))]
            if not b:continue
            sched=[int(r[3].timestamp()) for r in opening_schedule(date.fromisoformat(ds))]
            clocks={}
            for tr in tracks:
                off=index[(ds,tr,'LONDON')]['offset']
                if off is not None:clocks[tr]=[off,*[x+off for x in sched],*[index[(ds,tr,p)]['status'] for p in names]]
            data[symbol][ds]={'bars':b,'prev':None if d1 is None else [point(d1[2]),point(d1[3])],'clocks':clocks}
        assert len(data[symbol])>=500
    one=data['EURCAD']['2026-10-01']
    two=data['EURCAD']['2026-10-02']
    assert one['prev']==[161280,160798] and one['bars'][12][2]==161286
    assert two['bars'][63][3]==159905 and two['bars'][64][3]==160070
    assert two['clocks']['seasonal'][2]==two['bars'][60][0]
    assert all(x['confirmed'] in {u[0]+900 for u in data[x['symbol']][x['date']]['bars']} for x in setups)
    (dest/'referencias.js').write_text('window.ICT_REPLAY='+json.dumps(dict(days=data,setups=setups),separators=(',',':'),ensure_ascii=True)+';',encoding='utf8')
    print('PASS',sum(map(len,data.values())), 'dias/par con velas;',len(setups),'planes; referencias de las velas 13, 64 y 65 verificadas')
if __name__=='__main__':run(Path(sys.argv[1]))
