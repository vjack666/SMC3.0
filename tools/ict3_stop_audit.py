"""Read-only audit of the MT5 stop simulation; preserve the original runs."""
import json
from ict3_stop_1_vs_5 import OUT, S, P, paired, arm, point, span, load_bars, dt, select
from diario import mt5,connection,config
from collections import Counter
from pathlib import Path
from datetime import date, datetime, timezone
from sesiones import opening_schedule

def run():
    result=[]
    for sym in ('EURCAD','EURUSD'):
        rs=json.loads((OUT/(sym+'.json')).read_text(encoding='utf8'))
        with connection(config()):
            bars=load_bars(sym,'M15')
            cache={}
            shapes={}
            for r in rs:
                if 'entry' not in r:continue
                t=r['confirmed_broker']; o=r['opening_broker']; d=r['side']; k=r['pattern']; e=r['entry']; a=r['anchor']
                w=span(bars,o-S,o+6*S,S)
                found=select(w,'London' if k=='LONDON' else 'NY')
                assert k in found
                i,side,z,original=found[k]
                assert w[i][0]+S==t and side==d and r['fvg']==list(z)
                assert a==point(original[3] if d==1 else original[2])
                # Recover the first body-break candle independently of whether NY_A had its own FVG.
                if k.startswith('NY'):
                    v=w[1]
                    broken=next(b for b in w[2:6] if (b[1]<=v[2]<b[4] if d==1 else b[1]>=v[3]>b[4]))
                    assert a==e
                else:broken=w[1]
                structural=point(broken[3] if d==1 else broken[2])
                gap=d*(e-structural)
                diagnostic={}
                if k.startswith('NY'):
                    if gap<=0:
                        diagnostic={'status':'SIN_SEPARACION' if gap==0 else 'ANCLA_LADO_INCORRECTO'}
                    elif r['status']!='PAIRED_TICKS':diagnostic={'status':r['status']}
                    else:
                        if t not in cache:
                            rr=span(bars,t,t+8*S,S)
                            assert rr
                            qt,err=paired(rr,mt5.copy_ticks_range(sym,dt(t),dt(t+8*S),mt5.COPY_TICKS_ALL),t)
                            cache[t]=qt,err
                        qt,err=cache[t]
                        diagnostic={'status':err} if err else arm(d,e,structural,5,*qt,(t+S)*1000)
                key=(o,t)
                bx=shapes.get(key)
                if bx is None:
                    bx=[[b[0],*[point(x) for x in b[1:5]]] for u in range(o-S*2,t+S*8,S) if (b:=bars.get(u))]
                    shapes[key]=bx
                result.append({'symbol':sym,'date':r['date'],'track':r['track'],'pattern':k,'side':d,
                    'open':o,'confirmed':t,'anchorCandle':original[0],'breakCandle':broken[0],
                    'entry':e,'anchor':a,'structural':structural,'fvg':[point(x) for x in z],
                    'status':r['status'],'arms':r.get('arms',{}),'test':diagnostic,'bars':bx})
        print(sym,len(result),flush=True)
    counts=Counter((r['track'],r['pattern'],r['test'].get('status')) for r in result if r['pattern'].startswith('NY'))
    print(dict(counts),flush=True)
    template=Path('tools/ict3_stop_audit_template.html').read_text(encoding='utf8')
    payload=json.dumps(result,separators=(',',':'),ensure_ascii=True).replace('<','\\u003c')
    assert template.count('__CASE_DATA__')==1
    (OUT/'replay.html').write_text(template.replace('__CASE_DATA__',payload),encoding='utf8')
    for p in (Path('reports/ict3_visual/simulador-m15.html'),Path('tools/ict3_m15_october_section.html'),OUT/'index.html'):
        txt=p.read_bytes().decode('utf8')
        href='replay.html' if p.parent==OUT else '../ict3_stop_1_vs_5/replay.html'
        banner=f'<p id="audit-stops"><a href="{href}"><strong>Ver la simulación vela por vela: entrada, FVG y stop</strong></a></p>'
        if 'id="audit-stops"' in txt:continue
        pos=txt.index('</h1>')+5 if p.parent==OUT else txt.index('</p>',txt.index('id="stop-buffer-study"'))+4
        p.write_bytes((txt[:pos]+banner+txt[pos:]).encode('utf8'))
    target=next(x for x in result if (x['symbol'],x['date'],x['track'],x['pattern'])==('EURCAD','2026-10-02','seasonal','NY_B'))
    assert (target['anchor'],target['entry'],target['structural'])==(160070,160070,159905)
    print('OCT02',target['arms'],target['test'],flush=True)
if __name__=='__main__':run()
