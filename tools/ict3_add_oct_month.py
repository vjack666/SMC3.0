from collections import Counter
from datetime import date,timedelta,datetime,time
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import ict3_m15_both_observations as core
from diario import config,connection

START=date(2026,10,1); END=date(2026,11,1)
DATES=[START+timedelta(days=i) for i in range((END-START).days)]
GUAYAQUIL=ZoneInfo('America/Guayaquil'); NY=ZoneInfo('America/New_York')
BASE=Path('reports/ict3_visual')
DEST=Path('reports/ict3_m15_eurcad_eurusd')
def candidate(day):
    dst=datetime.combine(day,time(12),NY).dst()
    return 10800 if dst and dst.total_seconds() else 7200
def alt(day):
    return 7200 if day>=date(2026,10,26) else candidate(day)
def compile_month():
    core.START,core.END=START,END+timedelta(days=2)
    scenarios={n:{str(d):f(d) for d in DATES if d.weekday()<5} for n,f in [('ny_policy',candidate),('eu_alt',alt)]}
    assert [int(x[3].timestamp())%86400//3600 for x in core.opening_schedule(date(2026,10,28))]==[8,12]
    assert len(scenarios['ny_policy'])==22
    result={}
    for sym in ('EURCAD','EURUSD'):
        with connection(config()): b=core.read(sym)
        m=b['M15']; d1=b['D1']; dk=sorted(d1)
        st=core.stoch([r[:5] for r in m.values()])
        scenarios_out={}
        for name,offsets in scenarios.items():
            cases,cov=core.scan(b,offsets)
            assert sum(cov.values())==44
            scenarios_out[name]={'coverage':dict(cov),'cases':cases}
        monthly=[]
        for day in DATES:
            start=core.stamp(day)
            rows=[[*m[t][:5],*(round(x,2) if x is not None else None for x in st[t])] for t in range(start,start+86400,900) if t in m]
            prev_key=max([t for t in dk if t<start],default=None)
            prev=d1.get(prev_key)
            sched={n:[{'name':name,'brokerOpen':int(at.timestamp())+f(day)} for name,_,_,at in core.opening_schedule(day)] for n,f in [('ny_policy',candidate),('eu_alt',alt)]}
            monthly.append(dict(date=str(day),bars=rows,previous=prev[2:4] if prev else None,
                         offsets={n:f(day) for n,f in [('ny_policy',candidate),('eu_alt',alt)]},opening=sched))
        assert len(monthly)==31
        result[sym]={'days':monthly,'scenarios':scenarios_out}
        print(sym,len(monthly),sum(len(d['bars']) for d in monthly),len([d for d in monthly if d['bars']]),
              {n:v['coverage'] for n,v in scenarios_out.items()},flush=True)
    return result
if __name__=='__main__':
    res=compile_month()
    (DEST/'octubre_2026_month.json').write_text(json.dumps(res,ensure_ascii=True,separators=(',',':')),encoding='utf8')

