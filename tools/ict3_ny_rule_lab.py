"""Generate private Site's retrospective NY B rule lab; never edits strategy code."""
import csv,json,sys
from collections import Counter
from pathlib import Path

def margin(o,b,d):
    span=o[2]-o[3]
    assert span>0
    a=(b[4]-o[2 if d==1 else 3])*d
    assert a>0
    return a,span,4*a>=span

def run(dst):
    assert margin([0,100,120,100,110],[900,111,126,110,125],1)==(5,20,True)
    assert margin([0,100,120,100,110],[900,110,111,95,96],-1)==(4,20,False)
    ref=dst/'referencias.js'
    j=json.loads(ref.read_text('utf8').split('=',1)[1].rstrip(';\n'))
    src=Path('reports/ict3_ny_prior_day')
    keys={(r['pair'],r['track'],r['date']):r for r in csv.DictReader((src/'filtro_sombra_rechazo.csv').open(encoding='utf-8-sig'))}
    rows=[]
    for r in j['setups']:
        if r['pattern']!='NY_B': continue
        sym,tr,day=(r['symbol'],r['track'],r['date']); q=keys[sym,tr,day]
        t=r['confirmed']; bt=r['breakCandle']; start=r['open']
        assert start<bt and bt+900<=t and q['status']==r['test']['status']
        bars={b[0]:b for b in j['days'][sym][day]['bars']}
        a,h,p=margin(bars[start],bars[bt],r['side'])
        wick=int(q['would_exclude']=='True') if q['prev_level'] else None
        rows.append([sym,tr,day,wick,a,h,p,q['status'],float(q['mark_r']) if q['mark_r'] else None])
    assert len(rows)==len(keys)
    focus=[r for r in rows if r[:2]==['EURCAD','principal']]
    assert len(focus)==113 and Counter(r[7] for r in focus if r[3])=={'STOP':4,'NO_EXECUTABLE_TOUCH':9}
    (dst/'reglas-datos.js').write_text('window.ICT_RULES='+json.dumps(rows,separators=(',',':'))+';',encoding='utf8')
    with (dst/'reglas-casos.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['par','reloj','fecha','barrido_rechazado','margen_puntos','caja_puntos','cumple_25_por_ciento','resultado_base','r_al_corte'])
        w.writerows(rows)
    for name,keep in {'base':lambda r:True,'barrido':lambda r:r[3]!=1,'margen':lambda r:r[6],'ambas':lambda r:r[3]!=1 and r[6]}.items():
        x=[r for r in focus if keep(r)]
        print(name,len(x),dict(Counter(r[7] for r in x)),round(sum(r[8] or 0 for r in x),4),flush=True)
    idx=dst/'index.html'; s=idx.read_text('utf8'); tag='<div id="results"></div>'
    if 'href="reglas-ny.html"' not in s:
        assert s.count(tag)==1
        s=s.replace(tag,'<p><a href="reglas-ny.html"><strong>Laboratorio NY B: comparar reglas y ver qué entradas excluyen</strong></a></p>'+tag)
        idx.write_text(s,encoding='utf8')
if __name__=='__main__':run(Path(sys.argv[1]))

