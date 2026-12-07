import json,urllib.request
from datetime import datetime,timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from v5_phase2_intrabar import read_native,mt5,M15
def broker(dt):return int(dt.timestamp())+7200
def local(t):return datetime.fromtimestamp(t-7200,timezone.utc).astimezone(ZoneInfo('America/Guayaquil')).isoformat()
def candles_between(start,end,m):return [m[t] for t in range(start,end,900) if t in m and t+900<=end]
def span(b):return [round(min(x['low'] for x in b),5),round(max(x['high'] for x in b),5)] if b else None
j=json.load(urllib.request.urlopen('http://127.0.0.1:8766/api/openings?symbol=EURCAD',timeout=7))
if not mt5.initialize(): raise RuntimeError(mt5.last_error())
try:m=read_native(mt5.TIMEFRAME_M15,M15)
finally:mt5.shutdown()
out={}
for dd in (23,24):
 lo=broker(datetime(2026,11,dd,8,tzinfo=ZoneInfo('Europe/London')))
 ny=broker(datetime(2026,11,dd,8,tzinfo=ZoneInfo('America/New_York')))
 l=candles_between(lo,ny,m); first=m[ny]; n=candles_between(ny,ny+3600,m)
 mp={x['name']:x for x in j['checks'] if x['session_date']==f'2026-11-{dd}'}
 loL,hiL=span(l)
 cross='CLOSE_ABOVE_LONDON' if first['close']>hiL else 'CLOSE_BELOW_LONDON' if first['close']<loL else 'SWEEP_HIGH_CLOSE_INSIDE' if first['high']>hiL and first['low']>=loL else 'SWEEP_LOW_CLOSE_INSIDE' if first['low']<loL and first['high']<=hiL else 'TWO_SIDED_AMBIGUOUS' if first['low']<loL and first['high']>hiL else 'INSIDE_LONDON'
 out[str(dd)]=dict(london_start_ec=local(lo),ny_cutoff_ec=local(ny),London_n=len(l),expected=(ny-lo)//900,London_opening_box=span(l[:1]),London_to_ny_range=[loL,hiL],NY_opening_box=span([first]),NY_first_closed_ec=local(ny+900),NY_first_close=first['close'],NY_first_read=cross,NY_first_hour_close=n[-1]['close'],matches_app_london_reference=any(a['name']=='Londres' and abs(a['high']-hiL)<1e-7 and abs(a['low']-loL)<1e-7 for a in mp.get('Nueva York',{}).get('references',[])))
out['limit']='Two verified clocks, retrospective examples, no probability estimate.'
p=Path('reports/v5_phase2_intrabar/london_ny_replay.json');p.write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps(out))

