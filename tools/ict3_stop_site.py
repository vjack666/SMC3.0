"""Create sanitized static Site, all accounts, credentials and raw ticks excluded."""
from pathlib import Path
from collections import Counter
import json,csv,re,sys,html
src=Path('reports/ict3_stop_1_vs_5')
out=Path(sys.argv[1])
raw=(src/'replay.html').read_text(encoding='utf8')
match=re.search(r'<script type="application/json" id="payload">(.*?)</script>',raw,re.S)
rows=json.loads(match[1])
assert len(rows)==2320
groups=json.loads((src/'summary.json').read_text(encoding='utf8'))
labels={'LONDON':'Londres · ancla de apertura','NY_A':'Nueva York A · FVG en ruptura','NY_B':'Nueva York B · FVG posterior'}
tracks={'principal':'Horario contrastado por fecha','seasonal':'Sensibilidad +2/+3 estacional','fixed2':'Sensibilidad +2 fijo'}
known={'NO_EXECUTABLE_TOUCH','STOP','TP','OPEN','SPREAD_DISCARD','AMBIGUOUS_TICK','STOP_INVALID'}
status=['NO_EXECUTABLE_TOUCH','SPREAD_DISCARD','STOP','TP','OPEN','AMBIGUOUS_TICK','STOP_INVALID']
e=html.escape
def result(r):
    if r['pattern']=='LONDON':return r['arms'].get('5',{'status':r['status']})
    return r['test']
data=[]
with (out/'casos.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['fecha','par','horario','modelo','lado','fvg_desde','fvg_hasta','entrada','ancla_estructural','stop_5','objetivo_2r','resultado'])
    for r in rows:
        a=result(r); d=r['side']; risk=d*(r['entry']-r['structural'])
        sl=r['structural']-d*5 if r['pattern']=='LONDON' or risk>0 else None
        tp=r['entry']+d*2*(d*(r['entry']-sl)) if sl is not None and d*(r['entry']-sl)>0 else None
        def px(p):return '' if p is None else f'{p/100000:.5f}'
        w.writerow([r['date'],r['symbol'],r['track'],r['pattern'],'BUY' if d==1 else 'SELL',*[px(x) for x in r['fvg']],px(r['entry']),px(r['structural']),px(sl),px(tp),a['status']])
key={(g['track'],g['symbol'],g['pattern']):g for g in groups}
for (t,s,p),g in key.items():
    rr=[r for r in rows if (r['track'],r['symbol'],r['pattern'])==(t,s,p)]
    cnt=Counter(result(r)['status'] for r in rr)
    cov=g['coverage']
    assert len(rr)+sum(cov.get(k,0) for k in ('CLOCK_UNKNOWN','M15_OR_D1_MISSING','NO_SETUP'))==g['total']
    n=sum(cnt[z] for z in known)
    bad=sum(cnt[z] for z in ('SIN_SEPARACION','ANCLA_LADO_INCORRECTO'))
    d=dict(track=t,symbol=s,pattern=p,total=g['total'],no_setup=cov.get('NO_SETUP',0),clock_missing=cov.get('CLOCK_UNKNOWN',0),context_missing=cov.get('M15_OR_D1_MISSING',0),n=n,structure_rejected=bad,missing=len(rr)-bad-n,counts=dict(cnt))
    assert sum((d['no_setup'],d['clock_missing'],d['context_missing'],d['n'],d['structure_rejected'],d['missing']))==g['total']
    data.append(d)
(out/'resumen.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def record(t,s,p):return next(x for x in data if (x['track'],x['symbol'],x['pattern'])==(t,s,p))
info=record('principal','EURCAD','NY_B')
win=info['counts']['TP'];stop=info['counts']['STOP'];open_=info['counts']['OPEN']
example=next(r for r in rows if (r['date'],r['symbol'],r['track'],r['pattern'])==('2026-10-02','EURCAD','seasonal','NY_B'))
assert example['test']['status']=='TP' and example['test']['sl']==159900 and example['test']['tp']==160410
rules=[
('Londres','La primera M15 cerrada fija la dirección y el extremo de apertura. Se toma el primer FVG direccional elegible entre las velas 2 y 4. Stop cinco puntos más allá del extremo de apertura.'),
('Nueva York','La primera M15 cerrada fija la caja. Se toma la primera ruptura con cuerpo entre las velas 2 y 5. A usa el FVG confirmado en la ruptura; si el borde coincide con el ancla, no hay entrada. B usa un FVG nuevo en el cierre siguiente que se mantenga fuera de la caja, conservando el extremo de la ruptura inicial como ancla.'),
('Activación y objetivo','Primer toque ejecutable en la M15 siguiente al confirmar el FVG. Compra: Ask para activar, Bid para salir; venta: al revés. Si al tocar la salida ya está en el stop o más allá, se descarta. Stop a cinco puntos MT5 más allá del ancla, sin sumar spread; objetivo 2R con la entrada nominal. Seguimiento hasta dos horas desde la confirmación, sin comisiones ni deslizamiento.'),
('Cobertura y lectura','522 fechas laborables candidatas entre 27 nov 2024 y 26 nov 2026, no 522 sesiones operables. Reloj principal: EUR/USD H1 contrastado más cuatro días con evidencia directa; EUR/CAD comparte ese servidor. Las dos sensibilidades incluyen fechas con horario supuesto y no se suman al principal. Ticks no disponibles o no compatibles se excluyen; no se rellenan con velas.'),
('Contexto','Alto y bajo del día anterior, barrido y estocástico se registraron como contexto en el estudio base; no fueron filtros obligatorios del resultado. El backtest es retrospectivo, no valida rentabilidad en vivo.')]
h=['''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ICT 3.0 · Backtest estructural</title><style>
:root{font:16px system-ui;color:#182841;background:#f4f7fc}*{box-sizing:border-box}body{margin:0}main{max-width:1150px;margin:auto;padding:0 1.15rem 2.5rem}.hero{background:#172c49;color:white;padding:2.5rem 1.2rem}.hero>div{max-width:1110px;margin:auto}h1{font-size:clamp(2rem,6vw,3.7rem);margin:.3rem 0;line-height:1.03}h2{margin:.2rem 0 .8rem}h3{margin-bottom:.2rem}p{line-height:1.55;margin:.55rem 0}.tag{color:#bcd3fe;font-weight:650;letter-spacing:.02em}.quick{display:flex;gap:.6rem;flex-wrap:wrap;margin-top:1rem}.quick a{background:#e4eeff;text-decoration:none;padding:.65rem .85rem;border-radius:8px;color:#163d70;font-weight:650}.quick a:first-child{background:#87b5ff;color:#132846}.card{background:white;border:1px solid #d9e4f2;border-radius:14px;padding:1rem;margin:1rem 0}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;white-space:nowrap}th,td{text-align:right;border-bottom:1px solid #dfe7f2;padding:.6rem;font-size:.90rem}tr th:first-child{text-align:left}td.good{color:#075b46;font-weight:700}td.bad{color:#982841;font-weight:700}summary{cursor:pointer;font-weight:700}details p,.fine{color:#4a5a72;font-size:.93rem}.callout{border-left:5px solid #6487e9}.metric{display:grid;gap:.75rem;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));margin:1rem 0}.metric div{background:#edf3fd;padding:.75rem;border-radius:9px}.metric b{font-size:1.7rem;display:block}a{color:#194e96}a:focus-visible,summary:focus-visible{outline:3px solid #1b7be6;outline-offset:3px}
</style></head><body><header class="hero"><div><div class="tag">ICT 3.0 · MT5 M15 · 2 años</div><h1>Backtest del stop estructural</h1><p>EUR/CAD y EUR/USD · Londres y Nueva York · 27 nov 2024 a 26 nov 2026</p><p>El punto de entrada puede venir de un FVG posterior. El stop de Nueva York conserva la vela que rompió la caja.</p><div class="quick"><a href="replay.html">Abrir replay vela por vela</a><a href="casos.csv">Descargar casos</a><a href="#results">Ver resultados</a></div></div></header><main>''']
h.append(f'<section class="card callout"><h2>Lectura principal · EUR/CAD, Nueva York B</h2><p>Casos con horario contrastado y ticks disponibles. No se cuentan las operaciones sin cierre como pérdidas o ganancias.</p><div class="metric"><div><b>{info["n"]}</b>casos evaluables</div><div><b>{info["counts"].get("NO_EXECUTABLE_TOUCH",0)}</b>sin entrada</div><div><b>{win}</b>objetivos 2R</div><div><b>{stop}</b>stops</div><div><b>{open_}</b>sin resolver a 2 h</div></div><p>La corrección recupera entradas que se descartaban por tener el stop pegado al FVG. En esta muestra, los stops siguieron superando a los objetivos.</p></section>')
h.append('<section class="card"><h2>El caso del 2 de octubre</h2><p>EUR/CAD en Nueva York: ruptura en la vela 64, FVG confirmado al cerrar la 65 y activación en la 66. Entrada <strong>1,60070</strong>, stop <strong>1,59900</strong> (17 pips), objetivo <strong>1,60410</strong> alcanzado en la simulación. Esta fecha usa el reloj de sensibilidad estacional.</p><a href="replay.html">Ver las tres velas en el gráfico</a></section>')
h.append('<div id="results"></div>')
for t in tracks:
    subset=[r for r in data if r['track']==t]
    tlabel=tracks[t]
    h.append(f'<section class="card"><details {"open" if t=="principal" else ""}><summary>{e(tlabel)}</summary><p>Frecuencias por par y modelo, no rendimientos. A y B son variantes distintas y no se suman como operaciones independientes.</p><div class="scroll"><table><thead><tr><th>Par · modelo</th><th>Evaluables</th><th>Sin toque</th><th>Spread</th><th>Stop</th><th>2R</th><th>Abierta</th><th>Otros</th><th>Sin separación / ancla inválida</th><th>Sin setup</th><th>Datos faltantes*</th></tr></thead><tbody>')
    for r in subset:
        c=r['counts']; m=r['clock_missing']+r['context_missing']+r['missing']
        vals=[r['n'],*[c.get(k,0) for k in status[:5]],sum(c.get(k,0) for k in status[5:]),r['structure_rejected'],r['no_setup'],m]
        h.append('<tr><th scope="row">'+e(r['symbol']+' · '+labels[r['pattern']])+'</th>'+''.join(f'<td class="{("bad" if j==3 else "good" if j==4 else "")}">{v}</td>' for j,v in enumerate(vals))+'</tr>')
    h.append('</tbody></table></div><p>* Sumados solo como cobertura: reloj no confirmado, velas de contexto/seguimiento incompletas o falta de ticks. El <a href="resumen.json">resumen por estado</a> los separa.</p></details></section>')
h.append('<section class="card"><h2>Reglas y límites</h2>'+''.join('<h3>'+e(a)+'</h3><p>'+e(b)+'</p>' for a,b in rules)+'<p><a href="https://www.metatrader5.com/en/terminal/help/trading/general_concept">Referencia de MT5: precios Bid/Ask</a></p></section></main></body></html>')
(out/'index.html').write_text('\n'.join(h),encoding='utf8')
raw=raw.replace('../ict3_visual/simulador-m15.html','index.html').replace('>Simulador M15</a> · <a href="index.html">Resumen 1 vs 5 puntos</a>','>Volver a resultados</a>')
raw=raw.replace('0 0 1050 400','0 0 1120 400').replace('width="1050" height="400"','width="1120" height="400"').replace('x="942"','x="1038"').replace('← Vela','Vela anterior').replace('Vela →','Vela siguiente')
(out/'replay.html').write_text(raw,encoding='utf8')
assert all((out/x).is_file() for x in ['index.html','resumen.json','replay.html','casos.csv'])
for t in tracks:
    for s in ('EURCAD','EURUSD'):
        print(t,s,[(r['pattern'],r['n'],r['structure_rejected'],r['missing'],r['counts']) for r in data if (r['track'],r['symbol'])==(t,s)])
print('PASS:',len(rows),'configuraciones de setups en tres lecturas; controles de denominador y replay del 2 de octubre.')
