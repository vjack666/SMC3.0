"""Mission 1 only: point-in-time EUR/CAD D1 inventory, no global runner."""
from __future__ import annotations
import bisect,csv,hashlib,json,sys
from collections import Counter
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tools'),str(ROOT/'data'/'ict2')]
import MetaTrader5 as mt5
import pandas as pd
from london_ny_core import london_ny_cutoffs
from v5_zone_core import SWING_D1_LOOKBACK
from v5_revision_core import d1_id
from v5_phase1_zones import detect_fvg,detect_order_blocks,_swing_points
D1=86400
CUTOFF=1795568400  # 2026-11-24 18:00 Ecuador, broker +2 observed that date
OUT=ROOT/'reports'/'london_ny_replay_d1_review'
FIELDS=['symbol','session','cutoff','cutoff_utc','cutoff_broker','clock_status','id','type','direction','low','high','origin_open','known_at','active_at_cutoff','invalidated_at_asof','source_open','source_high','source_low','source_close','body_pips','body_direction','formation_has_nonadjacent_calendar_days']
SNAP=ROOT/'reports/ict3_london/snapshots'

def snapshot_evidence():
    evidence={}
    for path in sorted(SNAP.glob('????-??-??/london_0815/freshness_report.json')):
        b=path.read_bytes(); j=json.loads(b); detail=j.get('broker_clock') or {}
        off=j.get('broker_clock_offset_seconds')
        day=path.parent.parent.name
        stamp=detail.get('system_utc_epoch')
        raw=detail.get('offset_seconds_raw')
        if (off in (0,7200,10800) and stamp is not None and raw is not None and
            abs(raw-off)<=120 and not detail.get('override_applied') and
            datetime.fromtimestamp(stamp,timezone.utc).date().isoformat()==day):
            evidence[day]={'offset':off,'sha256':hashlib.sha256(b).hexdigest(),'source':str(path.relative_to(ROOT))}
    return evidence

def load_d1():
    if not mt5.initialize(): raise RuntimeError(mt5.last_error())
    try:
        raw=mt5.copy_rates_range('EURCAD',mt5.TIMEFRAME_D1,datetime(1995,1,1,tzinfo=timezone.utc),
                               datetime.fromtimestamp(CUTOFF,timezone.utc))
        if raw is None or not len(raw): raise RuntimeError(mt5.last_error())
    finally: mt5.shutdown()
    allrows={}
    for r in raw:
        t=int(r['time']); row=dict(time=t,**{k:round(float(r[k]),5) for k in ('open','high','low','close')})
        if t in allrows and allrows[t]!=row: raise ValueError(f'conflicting D1 {t}')
        allrows[t]=row
    return sorted(t for t in allrows),[allrows[t] for t in sorted(allrows) if t+D1<=CUTOFF]

def zone(kind,side,lo,hi,i,known,bars,times,nonadjacent=False):
    source=bars[i]; t=source['time']
    start=bisect.bisect_left(times,known)
    invalid=next((bar['time']+D1 for bar in bars[start:] if
                  (bar['close']<lo if side==1 else bar['close']>hi)),None)
    return {'id':d1_id('D1',t,kind),'type':kind,'direction':side,'low':lo,'high':hi,
            'origin_open':t,'known_at':known,'_invalid':invalid,
            **{'source_'+k:source[k] for k in ('open','high','low','close')},
            'body_pips':round(abs(source['close']-source['open'])*10000,1),
            'body_direction':'UP' if source['close']>source['open'] else 'DOWN' if source['close']<source['open'] else 'DOJI',
            'formation_has_nonadjacent_calendar_days':nonadjacent}

def active(z,cut):
    return z['known_at']<=cut and (z['_invalid'] is None or z['_invalid']>cut)

def catalog(bars):
    times=[x['time'] for x in bars];df=pd.DataFrame(bars)
    f=detect_fvg(df);o=detect_order_blocks(df)
    sw=_swing_points(df,SWING_D1_LOOKBACK)
    zz=[]
    def add(kind,d,lo,hi,i,k=None,gap=False):
        zz.append(zone(kind,d,float(lo),float(hi),i,times[i if k is None else k]+D1,bars,times,gap))
    for i,b in enumerate(bars):
        if i>=2:
            gap=times[i]-times[i-1]!=D1 or times[i-1]-times[i-2]!=D1
            if f.at[i,'fvg_bullish']:add('FVG',1,bars[i-2]['high'],b['low'],i,gap=gap)
            if f.at[i,'fvg_bearish']:add('FVG',-1,b['high'],bars[i-2]['low'],i,gap=gap)
        if o.at[i,'ob_bullish'] or o.at[i,'ob_bearish']:
            kind='REJECTION_BLOCK' if o.at[i,'pd_type']=='REJECTION_BLOCK' else 'OB'
            add(kind,1 if o.at[i,'ob_bullish'] else -1,o.at[i,'ob_bottom'],o.at[i,'ob_top'],i)
    for values,kind,side in [(sw[0],'SWING_HIGH',-1),(sw[1],'SWING_LOW',1)]:
        for i,p in values.dropna().items():
            add(kind,side,p,p,int(i),int(i)+SWING_D1_LOOKBACK)
    return sorted(zz,key=lambda z:(z['known_at'],z['type'],z['id']))

def run(timestamps,bars,evidence):
    times=[x['time'] for x in bars]; closes=[t+D1 for t in times]; z=catalog(bars)
    first=datetime.fromtimestamp(timestamps[0],timezone.utc).date()
    last=datetime.fromtimestamp(timestamps[-1],timezone.utc).date()
    brokerdates={datetime.fromtimestamp(t,timezone.utc).date() for t in timestamps}
    OUT.mkdir(exist_ok=True)
    counters=Counter(); examples=[]; excluded=[]; typecounts=Counter(x['type'] for x in z)
    with (OUT/'d1_verified.csv').open('w',newline='',encoding='utf-8') as fv,(OUT/'d1_exploratory.csv').open('w',newline='',encoding='utf-8') as fe:
        wv,we=[csv.DictWriter(f,fieldnames=FIELDS,extrasaction='ignore') for f in (fv,fe)]
        wv.writeheader();we.writeheader()
        for add in range((last-first).days+1):
            day=first+timedelta(days=add)
            if day.weekday()>=5:continue
            iso=day.isoformat();doc=evidence.get(iso)
            if day not in brokerdates:
                excluded.append((iso,'NO_NATIVE_D1_FOR_SESSION_DATE')); continue
            cutoffs=london_ny_cutoffs(day)
            for label,key in [('LONDON','london_open_utc'),('NEW_YORK','ny_open_utc')]:
                utc=cutoffs[key]; t=int(utc.timestamp())+(doc['offset'] if doc else 7200)
                if t>CUTOFF:excluded.append((iso,label+'_AFTER_FREEZE'));continue
                pi=bisect.bisect_right(closes,t)-1
                if pi<0:excluded.append((iso,label+'_NO_PREVIOUS_CLOSED_D1'));continue
                prior=bars[pi]
                part=[zone(kind,d,prior[k],prior[k],pi,closes[pi],bars,times)
                      for kind,d,k in [('PRIOR_DAY_HIGH',-1,'high'),('PRIOR_DAY_LOW',1,'low')]]
                part.extend(x for x in z if x['known_at']<=t)
                mode='VERIFIED' if doc else 'EXPLORATORY_FIXED_PLUS2'
                counters[mode+'_cutoffs']+=1; counters[mode+'_rows']+=len(part)
                writer=wv if doc else we
                for x in part:
                    yr=dict(x,symbol='EURCAD',session=iso,cutoff=label,cutoff_utc=utc.isoformat(),
                            cutoff_broker=t,clock_status=mode,active_at_cutoff=active(x,t),
                            invalidated_at_asof=x['_invalid'] if x['_invalid'] is not None and x['_invalid']<=t else None)
                    assert yr['known_at']<=t and yr['origin_open']+D1<=yr['known_at']
                    writer.writerow(yr)
                if doc:
                    examples.append(dict(session=iso,cutoff=label,prior_day_source=prior['time'],pdh=prior['high'],
                                         pdl=prior['low'],d1_open=prior['open'],d1_close=prior['close'],
                                         active=Counter(x['type'] for x in part if active(x,t))))
    with (OUT/'d1_exclusions.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['date','reason']);w.writerows(excluded)
    report=dict(mode='MISSION_1_ONLY_NO_ORDER',symbol='EURCAD',freeze_broker=CUTOFF,
         first_d1_open_broker=times[0],last_d1_open_broker=times[-1],d1_closed=len(bars),
         market_data_sha256=hashlib.sha256(json.dumps(bars,separators=(',',':')).encode()).hexdigest(),
         d1_open_ignored=len(timestamps)-len(bars),inventory_counts=typecounts,counts=counters,
         evidence=evidence,verified_examples=examples,exclusions=dict(Counter(x[1] for x in excluded)),
         limits=['Native MT5 D1 with start-of-day raw broker labels and nominal 24h close.',
             'Unverified historical dates are exported separately under hypothetical fixed +2, not primary.',
             'Swings confirmed at close of 30th subsequent available D1 candle; validity is subsequent D1 close through level, not BOS.',
             'FVG/OB use the existing ICT2 detector. Bodies and wicks are exported separately; no trading signal.',
             'Day gap flag is descriptive and can include weekends; no missing bars are fabricated.'])
    (OUT/'d1_summary.json').write_text(json.dumps(report,indent=2,sort_keys=True),encoding='utf-8')
    print(json.dumps(report,sort_keys=True))

def tests():
    b=[{'time':0,'open':1.2,'high':1.3,'low':.9,'close':.95},
       {'time':D1,'open':1.2,'high':1.3,'low':1.1,'close':1.2},
       {'time':2*D1,'open':1.2,'high':1.3,'low':.9,'close':.9}]
    z=zone('FVG',1,1,1.1,1,2*D1,b,[x['time'] for x in b])
    assert not active(z,2*D1-1)
    assert active(z,2*D1)
    assert active(z,3*D1-1)
    assert not active(z,3*D1)
    assert z['_invalid']==3*D1 and z['body_direction']=='DOJI'
    assert london_ny_cutoffs(date(2026,11,24))['ny_open_utc'].hour==13
    assert london_ny_cutoffs(date(2026,7,1))['ny_open_utc'].hour==12
    print('7 checks OK')

if __name__=='__main__':
    tests()
    if '--tests' not in sys.argv:run(*load_d1(),snapshot_evidence())

