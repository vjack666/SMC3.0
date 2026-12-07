"""Render the paired simulation summary for the existing local replay."""
from pathlib import Path
import json, html
from collections import Counter
ROOT=Path('reports/ict3_stop_1_vs_5')
CATS={'NO_EXECUTABLE_TOUCH':'Sin toque ejecutable','SPREAD_DISCARD':'Descartada por spread','STOP_INVALID':'Stop sin geometría válida','STOP':'Stop alcanzado','TP':'Objetivo alcanzado','OPEN':'Sin resolver a las 2 h','AMBIGUOUS_TICK':'Orden de ticks ambiguo'}
TRACKS={'principal':'Reloj alineado por fecha','seasonal':'Exploratorio: +2/+3 según Nueva York','fixed2':'Exploratorio: +2 fijo cuando no hay evidencia'}
PAT={'LONDON':'Londres · stop en apertura','NY_A':'Nueva York A · stop en ruptura','NY_B':'Nueva York B · stop en confirmación siguiente'}
DATA={'CLOCK_UNKNOWN':'Sin reloj alineado','M15_OR_D1_MISSING':'Contexto M15/D1 no disponible','M15_HORIZON_MISSING':'Faltan M15 de seguimiento','NO_TICKS':'Sin ticks','INVALID_TICKS':'Ticks inválidos','TICK_BAR_EMPTY':'M15 sin ticks','TICK_BAR_MISMATCH':'Ticks no coinciden con M15'}
def e(s):return html.escape(str(s))
def pc(n,d):return f'{n/d:.1%}' if d else '—'
def run():
    data=json.loads((ROOT/'summary.json').read_text(encoding='utf8'))
    spec=json.loads((ROOT/'protocol.json').read_text(encoding='utf8'))
    parts=['<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>ICT 3.0 · Stop de 1 vs 5 puntos</title>',
           '<style>body{max-width:1120px;margin:auto;padding:2rem 1rem;font:16px system-ui;color:#172337;background:#f4f7fb}h1{margin:.3rem 0}section,article,details{background:white;border:1px solid #d9e3ef;padding:1rem;margin:1rem 0;border-radius:12px}summary{cursor:pointer;font-weight:650}table{border-collapse:collapse;width:100%;margin:.4rem 0}td,th{text-align:left;padding:.5rem;border-bottom:1px solid #e0e7ef}a{color:#154886}.tag{color:#3b536e}.scroll{overflow-x:auto}.fine{color:#465c74}</style>',
           '<a href="../ict3_visual/simulador-m15.html">← Simulador M15</a><h1>¿Qué cambia con cinco puntos?</h1>',
           '<p>EUR/CAD y EUR/USD · 27 nov 2024 a 26 nov 2026 · comparación de los mismos setups M15 con stop de 1 vs 5 puntos de MT5. El spread se comprueba con los ticks; no se añade al margen. Sin órdenes reales.</p>',
           '<p><a href="cases.csv">Descargar casos CSV</a> · <a href="summary.json">Resumen JSON</a> · <a href="protocol.json">Protocolo completo</a> · <a href="https://www.metatrader5.com/en/terminal/help/trading/general_concept">Bid y Ask según MetaTrader</a></p>',
           '<p class="fine">«Sin setup» significa que la regla no se completó. «Sin toque» significa que no llegó al precio ejecutable antes de vencer. «Descartada por spread» significa que al tocar la entrada el precio de salida ya estaba en el stop o más allá. Las tasas de STOP y TP incluyen todos los casos con ticks compatibles como denominador, no solo los activados.</p>']
    for track in TRACKS:
        ls=[r for r in data if r['track']==track]
        parts.append(f'<section><h2>{e(TRACKS[track])}</h2>')
        if track=='principal':parts.append('<p>EUR/CAD usa el reloj del mismo servidor. Lo contrastamos con una fuente independiente de EUR/USD o con mediciones fechadas de MT5. Los días sin esa evidencia quedan fuera del resultado principal.</p>')
        else:parts.append('<p>Incluye fechas con reloj supuesto y también las fechas alineadas. No sumar a la muestra principal ni a la otra sensibilidad.</p>')
        for r in ls:
            n=r['paired'];cov=r['coverage'];no=cov.get('NO_SETUP',0)
            sec=f'<details {"open" if track=="principal" else ""}><summary>{e(r["symbol"])} · {e(PAT[r["pattern"]])} · {n} comparables</summary>'
            desc=', '.join(f'{DATA[k]}: {v}' for k,v in cov.items() if k in DATA) or 'ninguna'
            sec+=f'<p>{r["total"]} días laborables candidatos; {no} sin setup; exclusiones: {e(desc)}. Entre los comparables, {r["visual_no"]} no tocaron el borde en el gráfico; {r["visual_retest_no_exec"]} sí lo tocaron visualmente pero quedaron sin toque ejecutable en ambas variantes.</p>'
            sec+='<div class="scroll"><table><thead><tr><th>Resultado</th><th>1 punto</th><th>5 puntos</th></tr></thead><tbody>'
            for key,name in CATS.items():
                vals=[r[x].get(key,0) for x in ('one','five')]
                sec+=f'<tr><td>{name}</td>'+''.join(f'<td>{v} ({pc(v,n)})</td>' for v in vals)+'</tr>'
            sec+='</tbody></table></div>'
            moves=[(k.split(' -> '),v) for k,v in sorted(r['transitions'].items(),key=lambda kv:-kv[1]) if len(set(k.split(' -> ')))==2]
            if moves:sec+='<p><b>Cambios en los mismos casos:</b> '+ '; '.join(f'{e(CATS[a])} → {e(CATS[b])}: {v}' for (a,b),v in moves)+'.</p>'
            else:sec+='<p>Sin cambios de resultado entre márgenes en los casos comparables.</p>'
            parts.append(sec+'</details>')
        parts.append('</section>')
    parts.append('<details><summary>Cómo se hizo la simulación</summary><dl>'+''.join(f'<dt><b>{e(k)}</b></dt><dd>{e(v)}</dd>' for k,v in spec.items())+'</dl></details></html>')
    dest=ROOT/'index.html'
    dest.write_text('\n'.join(parts),encoding='utf8')
    replay=ROOT.parent/'ict3_visual'/'simulador-m15.html'
    template=Path('tools/ict3_m15_october_section.html')
    marker='<section id="oct-month" aria-labelledby="month-title">'
    link='<p id="stop-buffer-study" class="small"><a href="../ict3_stop_1_vs_5/index.html">Comparativo histórico de stops: 1 vs 5 puntos (dos años)</a></p>'
    for p in (replay,template):
        raw=p.read_bytes()
        old=raw.decode('utf8')
        if 'id="stop-buffer-study"' in old:continue
        if marker not in old:
            # Template uses month insertion placeholder; HTML output is the entry point.
            if p==template:continue
            raise RuntimeError('October replay marker not found')
        if old.count(marker)!=1:raise RuntimeError('Ambiguous replay insert')
        new=old.replace(marker,marker+link,1)
        p.write_bytes(new.encode('utf8'))
        assert p.read_bytes().decode('utf8').replace(link,'',1)==old
    print('REPORT PASS',dest)
if __name__=='__main__':run()
