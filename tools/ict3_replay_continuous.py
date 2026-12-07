from pathlib import Path
import re,sys,json,hashlib
root=Path(sys.argv[1])
p=root/'replay.html'
s=p.read_text(encoding='utf8')
ref=(root/'referencias.js').read_text(encoding='utf8')
d=json.loads(ref.removeprefix('window.ICT_REPLAY=').removesuffix(';'))
for symbol,dates in d['days'].items():
    vals=list(dates)
    assert vals==sorted(vals) and vals[0]=='2024-11-27' and vals[-1]=='2026-11-26'
    assert all(v['bars'] and all(a[0]<b[0] for a,b in zip(v['bars'],v['bars'][1:])) for v in dates.values())
    print(symbol,len(vals),sum(len(v['bars']) for v in dates.values()),vals[0],vals[-1])
def swap(old,new):
    global s
    if s.count(old)!=1:raise ValueError(old[:150])
    s=s.replace(old,new)
swap('</style>','.rules{display:grid;gap:.4rem;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));padding:0;list-style:none;margin:.5rem 0}.rules li{padding:.5rem .65rem;border-radius:6px;border:1px solid #d7e3f2}.rules b{display:block}.rules small{color:inherit}.rules .ok{background:#e8f5ee;color:#1a5942}.rules .no{background:#f9e9eb;color:#922f3e}.rules .na{background:#f0f3f8;color:#455a73}.rules .wait{background:#fff4d9;color:#705100}#coverage{font-size:.91rem;margin:.6rem 0 0}#rangeNav{margin-top:.5rem}#coverage strong{color:#153d71}</style>')
swap('<label>Velas en pantalla', '''<label>Velocidad<select id="speed"><option value="550">Normal</option><option value="125">Rápida (8 velas/s)</option><option value="33">Turbo (30 velas/s)</option></select></label>
<label class="checkbox"><input id="continuous" type="checkbox" checked> Continuar al día siguiente</label>
<label>Velas en pantalla''')
swap('<label for="slider"', '''<div class="flex" id="rangeNav"><button id="first">Ir al primer día</button><button id="priorDate">Día anterior</button><button id="nextDate">Día siguiente</button><a href="index.html#results">Ver resultados de los dos años</a></div>
<p class="sub" id="coverage"></p>
<label for="slider"''')
swap('<dl id="refs"></dl><div class="status" id="decision" aria-live="polite"></div>', '''<dl id="refs"></dl><div class="status" id="decision" aria-live="polite"></div>
<h2>Qué reglas se cumplen hasta esta vela</h2><ul id="ruleList" class="rules"></ul>''')
swap('function refresh(){\n stopPlay();', 'function refresh(fromStart=false, keepPlaying=false){\n if(!keepPlaying)stopPlay();')
swap('go(i>=0?i+1:1);','go(!fromStart&&i>=0?i+1:1);')
swap("const off=", "const off=") if False else None
swap(" $('decision').textContent=status;", """ $('decision').textContent=status;
 drawRules(b,until,d,status,planState);
 const dateSelect=$('day'), days=Object.keys(model.days[$('pair').value]), di=dateSelect.selectedIndex;
 $('coverage').textContent='Historial MT5: '+days[0]+' a '+days.at(-1)+' · fecha '+(di+1)+' de '+days.length+' con velas · se omiten fechas sin datos.';
 $('priorDate').disabled=di<=0; $('nextDate').disabled=di>=days.length-1;
""")
swap("for(const id of ['day','track','pattern'])$(id).onchange=refresh;", "for(const id of ['day','track','pattern'])$(id).onchange=()=>refresh();")
swap("""$('play').onclick=()=>{if(timer){stopPlay();return}if(n===day.bars.length)go(1);$('play').textContent='Pausar';timer=setInterval(()=>{go(n+1);if(n===day.bars.length)stopPlay()},550)};""", """function dateBy(delta, keep=false){
 const d=$('day'), target=d.selectedIndex+delta;
 if(target<0||target>=d.options.length)return false;
 d.selectedIndex=target;refresh(true,keep);return true;
}
function advancePlayback(){
 if(n<day.bars.length){go(n+1);return}
 if(!$('continuous').checked||!dateBy(1,true))stopPlay();
}
function play(){
 $('play').textContent='Pausar';
 timer=setInterval(advancePlayback,Number($('speed').value));
}
$('play').onclick=()=>{
 if(timer){stopPlay();return}
 if(n===day.bars.length&&$('continuous').checked&&!dateBy(1,true)){return}
 if(n===day.bars.length)go(1);
 play();
};
$('speed').onchange=()=>{if(timer){stopPlay();play()}};
$('first').onclick=()=>{$('day').selectedIndex=0;refresh(true)};
$('priorDate').onclick=()=>dateBy(-1);$('nextDate').onclick=()=>dateBy(1);""")
rules="""
function drawRules(b,until,d,state,planState){
 const {h,lo,l,y,sw,m,a,sl,tp}=d, mode=$('pattern').value, london=mode==='LONDON';
 const op=london?l:y, start=c?.[london?1:2], haveClock=!!c;
 const add=[], put=(name,k,msg)=>add.push([name,k,msg]);
 put('Niveles del día anterior',h==null?'na':'ok',h==null?'No hay D1 anterior disponible.':'PDH '+F(h)+' · PDL '+F(lo)+'. Solo contexto.');
 const before=haveClock?sw.filter(x=>x[0]<c[1]):[];
 const complete=haveClock&&until>=c[1];
 put('Barrido antes de Londres','na',!haveClock?'Sin reloj para clasificarlo.':before.length?before.map(x=>x[2]).filter((x,i,a)=>a.indexOf(x)===i).join(' y ')+' con cierre de regreso. Solo contexto.':complete?'No se observó en las velas disponibles. No es requisito.':'Se observa mientras avanza; no es requisito.');
 put('Primera M15 de '+(london?'Londres':'Nueva York'),op?'ok':haveClock&&until<(start+900)?'wait':'na',op?'Cerrada. Alto '+F(op[2])+' · bajo '+F(op[3])+'.':haveClock?'La primera vela aún no ha cerrado o falta en MT5.':'Sin reloj alineado para este día.');
 let br;
 if(!london&&op)br=b.find(v=>v[0]>=start+900&&v[0]<=start+3600&&((v[1]<=op[2]&&v[4]>op[2])||(v[1]>=op[3]&&v[4]<op[3])));
 if(!london)put('Primera ruptura de la caja con cuerpo',!op?'wait':br?'ok':until>=start+4500?'no':'wait',br?moment(br[0]+900,c[0])+' · cierre '+F(br[4])+'.':!op?'Primero debe existir la caja.':until>=start+4500?'No ocurrió en las cuatro velas evaluadas.':'Aún dentro de la ventana de búsqueda.');
 if(london&&op)put('Dirección de apertura',op[4]===op[1]?'no':'ok',op[4]===op[1]?'Apertura sin cuerpo direccional.':op[4]>op[1]?'Alcista. Se busca FVG alcista.':'Bajista. Se busca FVG bajista.');
 const expired=haveClock&&(london?until>=start+3600:mode==='NY_A'?!!br||until>=start+4500:br?until>=br[0]+1800:until>=start+4500);
 put('FVG de tres velas cerradas',m?'ok':expired?(planState==='M15_OR_D1_MISSING'?'na':'no'):'wait',m?'Confirmado en '+moment(m.confirmed,c[0])+' · '+m.fvg.map(F).join(' a ')+'.':expired?(planState==='M15_OR_D1_MISSING'?'Faltan velas para evaluarlo.':'No hubo FVG elegible para este plan.'):'Sin confirmar todavía.');
 put('Separación y stop estructural',!m?'wait':sl==null||tp==null?'no':'ok',!m?'Sin FVG confirmado.':sl==null||tp==null?'El borde de entrada no deja una separación válida respecto del ancla.':'Ancla '+F(m.structural)+' · SL '+F(sl)+' · objetivo '+F(tp)+'.');
 let stage='wait', note='Hasta que haya FVG y stop válido no se evalúa la entrada.';
 if(m&&sl!=null&&tp!=null){
   if(!a||!['NO_EXECUTABLE_TOUCH','SPREAD_DISCARD','STOP','TP','OPEN','AMBIGUOUS_TICK'].includes(a.status)){stage='na';note='Datos de ejecución no verificables.';}
   else if(a.future_entry_tick<until*1000){stage=a.status==='SPREAD_DISCARD'?'no':'ok';note=a.status==='SPREAD_DISCARD'?'El spread cruza el stop en el toque.':'Hubo toque ejecutable Bid/Ask.';}
   else if(until>=m.confirmed+900){stage='no';note='No hubo toque ejecutable en la M15 siguiente.';}
   else note='Esperando la siguiente M15.';
 }
 put('Entrada después del cierre',stage,note);
 $('ruleList').innerHTML=add.map(([label,cl,msg])=>'<li class="'+cl+'"><b>'+label+'</b><small>'+msg+'</small></li>').join('');
}
"""
swap('setupDay(\'2026-10-02\');',rules+'\n'+"""setupDay('2026-10-02');""")
p.write_text(s,encoding='utf8')
home=root/'index.html'
h=home.read_text(encoding='utf8')
assert h.count('Abrir replay vela por vela')==1
home.write_text(h.replace('Abrir replay vela por vela','Reproducir los dos años vela por vela'),encoding='utf8')
print('PASS replay controls; historical dataset SHA256',hashlib.sha256(ref.encode()).hexdigest())
