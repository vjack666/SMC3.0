from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'replay.html'
s=p.read_text(encoding='utf8')
def swap(a,b):
    global s
    if s.count(a)!=1:raise ValueError(a[:130])
    s=s.replace(a,b)
swap('<a href="replay-stops.html">Comparativo de stops</a>','<a href="#estructura">Contexto ICT</a>')
swap('</style>', '''.context-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,390px),1fr));gap:.8rem}.context-cards article{border:1px solid #d7e3f2;border-radius:8px;padding:.65rem}.context-cards h3{font-size:1rem;margin:.15rem 0}.context-cards table,#groups table{width:100%;border-collapse:collapse;white-space:nowrap}.context-cards th,.context-cards td,#groups th,#groups td{text-align:left;border-bottom:1px solid #d7e3f2;padding:.4rem;font-size:.88rem}.grouphelp{color:#475b73;font-size:.92rem}</style>''')
swap('<script src="referencias.js"></script>', '''<section class="panel" id="estructura">
<h2>Contexto ICT 3.0 al cierre</h2>
<p class="grouphelp">La dirección de fondo sigue D1, luego H4 y luego H1. El régimen ICT y la fase Wyckoff se muestran aparte: una acumulación no es automáticamente una compra, y un retroceso no equivale a cambio de tendencia. Este contexto no aprueba ni bloquea entradas.</p>
<div id="contextCards" class="context-cards"></div>
<details><summary>Comparar resultados por contexto</summary>
<p class="grouphelp">Muestra histórica del par, reloj y plan activos. Este resumen sí cuenta resultados conocidos del periodo; no forma parte del avance vela por vela. «Otros / sin datos» incluye ausencia de ticks, ancla incompatible, spread u otros descartes. Relojes hipotéticos y contrastados no se mezclan.</p>
<label>Separar por<select id="axis"><option>Alineación</option><option>Régimen H1 ICT</option><option>Fase H1 Wyckoff</option></select></label><div id="groups"></div>
<p><a href="contexto-resultados.csv">Descargar desglose por resultado</a></p></details></section>
<script src="referencias.js"></script><script src="estructura.js"></script>''')
swap(" $('decision').textContent=status;", " $('decision').textContent=status;\n renderContext(until);")
js=(root.parent/'ict3-context-ui.js').read_text(encoding='utf8')
swap("setupDay('2026-10-02');",js+"\nsetupDay('2026-10-02');")
p.write_text(s,encoding='utf8')
home=root/'index.html'
h=home.read_text(encoding='utf8')
anchor='<a href="#results">Ver resultados</a>'
assert h.count(anchor)==1
home.write_text(h.replace(anchor,anchor+'<a href="replay.html#estructura">Comparar por contexto ICT</a>'),encoding='utf8')
print('PASS: contexto y reporte integrados; no se tocó el dataset ni las reglas.')
