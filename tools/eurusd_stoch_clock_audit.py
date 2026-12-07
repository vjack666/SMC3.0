"""Independent UTC alignment and clock-robust follow-up for the frozen replay."""
from collections import Counter, defaultdict
from datetime import datetime, timezone, date
from statistics import median
from pathlib import Path
from hashlib import sha256
import csv,json
from eurusd_stoch_london_ny import ROOT,OUT,raw,stoch,dates,stamp,run_case,dated_evidence,rate

TARGET=ROOT/'reports'/'eurusd_stoch_london_ny_clock_audit'
UTC=timezone.utc
UTC_SOURCE=ROOT/'datasets'/'eurusd_dukascopy_20y'/'EURUSD_H1.csv'
SHA='c83e608678f98c55fbddeecc1b363ff3c6c3b8cee0ac95c3c34318a5a24a1139'
WINDOW_CHECK=date(2025,7,1)
OFFSETS=tuple(i*3600 for i in range(-1,6))
FAMILIES=('SWEEP','FAILED_BREAK','BREAK')

def estimate(ref,hours):
    # Same UTC hours for every clock candidate to avoid coverage-driven pairing.
    common=[(t,r) for t,r in ref if all(t+h in hours for h in OFFSETS)]
    n=len(common)
    if n<12:return dict(status='TOO_FEW_COMMON_HOURS',n=n)
    errors={}
    for h in OFFSETS:
        a=[sum(abs(x-y) for x,y in zip(r,hours[t+h]))*10**4/4 for t,r in common]
        errors[h]=round(median(a),5)
    best,runner=sorted(OFFSETS,key=errors.get)[:2]
    e,gap=errors[best],errors[runner]-errors[best]
    status='ALIGNED_H1' if best in (0,7200,10800) and e<=1.0 and gap>=1.0 and errors[runner]>=2*e else 'INCONCLUSIVE'
    return dict(status=status,n=n,best=best,runner=runner,median_abs_pips=errors[best],gap_pips=round(gap,5),errors=errors)

def cohorts(rows):
    out={}
    for family in FAMILIES:
        rr=[x for x in rows if x.get('family')==family and x.get('context') is not None and x.get('noon_result')!='MISSING']
        out[family]={key:rate([x for x in rr if flag is None or x['context']==flag])
            for key,flag in [('price_only',None),('context_yes',True),('context_no',False)]}
    return out

def encode(r):
    if r is None:return None
    return tuple(r.get(k) for k in ('status','family','side','context','ny_opening_result','noon_result','closing_result','PDH','PDL'))+tuple(
        tuple(r['openings'][n][k] for k in ('PDH','PDL','prior_high_inside','prior_low_inside','london_high','london_low'))
        for n in ('London','NY')) if r['status']=='OK' else None

def checks():
    t0=120*3600
    h={t0+i*3600:(1+i*.0008,1.0002+i*.0008,.9998+i*.0008,1.0001+i*.0008) for i in range(24)}
    ref=[(t-3*3600,r) for t,r in h.items()]
    a=estimate(ref,h)
    assert a['best']==10800 and a['status']=='ALIGNED_H1'
    assert estimate(ref[:2],h)['status']=='TOO_FEW_COMMON_HOURS'
    assert estimate([(t,r) for t,_ in ref for r in [(1,)*4]],{t:(1,)*4 for t in h})['status']=='INCONCLUSIVE'

def main():
    checks()
    assert sha256(UTC_SOURCE.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==SHA,'Unexpected reference H1 checksum'
    TARGET.mkdir(parents=True,exist_ok=True)
    S=dict(reference='Local Dukascopy EURUSD bid H1, UTC hour opening, used only for time alignment',
      method='Aggregate four contiguous MT5 M15 to H1. Compare 06:00-18:59 UTC hours, matched set across -1h through +5h shifts. >=12 hours, <=1 pip for best median mean absolute OHLC error, >=1 pip gap and at least double error for next shift. Accepted best offsets 0/+2/+3 only. No propagation to other days. Dated direct evidence remains separate.',
      retrospective_check=str(WINDOW_CHECK),invariance='Fixed +2 and seasonal +2/+3 agree on pattern, side, context, PDH/PDL and opening geometry classifications, and NY opening/noon/closing labels. Descriptive robustness only: selection conditions on aftermath. Track differs from verified replay.',
      constraints='Frozen strategy and classification unchanged, not an entry, no gains or losses. Original June 2026 holdout preserved; H1 file ends in 2025.')
    (TARGET/'protocol.json').write_text(json.dumps(S,indent=2),encoding='utf8')
    ref=defaultdict(list)
    with UTC_SOURCE.open(encoding='utf-8-sig') as f:
        for x in csv.DictReader(f):
            dt=datetime.fromisoformat(x['time']).replace(tzinfo=UTC)
            if 6<=dt.hour<=18 and 2024<=dt.year<=2025:
                ref[dt.date()].append((int(dt.timestamp()),tuple(float(x[k]) for k in ('open','high','low','close'))))
    b=raw(); m=b['M15']; d=b['D1']; prev=dict(zip(list(d)[1:],d)); k=stoch(list(m.values()))
    agg={}
    for t in m:
        if t%3600==0 and all(t+i*900 in m for i in range(4)):
            v=[m[t+i*900] for i in range(4)]
            agg[t]=(v[0][1],max(x[2] for x in v),min(x[3] for x in v),v[-1][4])
    ev=dated_evidence(); align=[]; matched=[]
    for day in dates():
        ds=str(day)
        audit=estimate(ref.get(day,[]),agg) if day<=date(2025,12,31) else dict(status='NO_REFERENCE_2026',n=0)
        align.append(dict(date=ds,**audit))
        if audit['status']=='ALIGNED_H1':
            if ds in ev: assert ev[ds][0]==audit['best'], ('conflicting time evidence',day)
            r=run_case(day,audit['best'],m,d,prev,k)
            matched.append(dict(r,clock_evidence='ALIGNED_INDEPENDENT_H1',median_alignment_error_pips=audit['median_abs_pips']))
    orig=json.loads((OUT/'days.json').read_text(encoding='utf8'))
    fixed={x['date']:x for x in orig if x['track']=='fixed_plus2'}
    seas={x['date']:x for x in orig if x['track']=='seasonal_plus2_plus3'}
    invariant=[x for ds,x in fixed.items() if encode(x) is not None and encode(x)==encode(seas[ds])
        and x['split']=='holdout' and x.get('family') and x.get('context') is not None and x['noon_result']!='MISSING']
    stable_noon=[x for ds,x in fixed.items() if x['split']=='holdout' and x.get('family') and x.get('context') is not None
          and x.get('noon_result')!='MISSING' and [x.get(j) for j in ('family','side','context','noon_result')]
          ==[seas[ds].get(j) for j in ('family','side','context','noon_result')]]
    summaries={
      'clock_status':dict(Counter(r['status'] for r in align)),
      'matched_offsets':dict(Counter(r['best']//3600 for r in align if r['status']=='ALIGNED_H1')),
      'median_error_pips':median(r['median_abs_pips'] for r in align if r['status']=='ALIGNED_H1') if matched else None,
      'aligned_case_status':dict(Counter(r['status'] for r in matched)),
      'aligned_all':cohorts(matched),
      'aligned_before_2025_07':cohorts([x for x in matched if x['date']<str(WINDOW_CHECK)]),
      'aligned_after_2025_07':cohorts([x for x in matched if x['date']>=str(WINDOW_CHECK)]),
      'holdout_2026_full_label_invariance':cohorts(invariant),
      'holdout_2026_noon_label_invariance':cohorts(stable_noon),
    }
    for fam in FAMILIES:
        possible=[r for r in matched if r.get('family')==fam and r.get('context') and r['noon_result'] in ('CONTRARY','CONFIRMS')]
        summaries['examples_'+fam]={y:[{key:r.get(key) for key in ('date','offset','side','PDH','PDL','pattern_time_ec','noon_result')}
            for r in possible if r['noon_result']==y][:2] for y in ('CONTRARY','CONFIRMS')}
    for name,obj in [('clock_by_date',align),('replay_with_h1_alignment',matched),('holdout_invariant',invariant),('summary',summaries)]:
        (TARGET/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=1),encoding='utf8')
    print('alignment',summaries['clock_status'],summaries['matched_offsets'],'median error',summaries['median_error_pips'])
    for name in ('aligned_all','aligned_before_2025_07','aligned_after_2025_07','holdout_2026_full_label_invariance','holdout_2026_noon_label_invariance'):
        print(name)
        for f,v in summaries[name].items():print(f,[str(a.get('y',0))+'/'+str(a['n']) for a in v.values()])
    print(json.dumps({key:val for key,val in summaries.items() if key.startswith('examples')}))

if __name__=='__main__':main()

