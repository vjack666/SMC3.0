"""Audit the exact historical continuation replay with the independently aligned clock."""
import json,sys
from pathlib import Path

P=Path(__file__).resolve().parent
R=P.parent
W=R/'reports'/'ict3_filter_audit'
S=P/'eurusd_ny_fvg_retest_2y.py'
x=S.read_text(encoding='utf8')
def one(a,b):
 global x
 assert x.count(a)==1,a
 x=x.replace(a,b)
one("OUT=ROOT/'reports'/(S.lower()+'_ny_fvg_retest_2y'+('_wide' if WIDE else ''))",
    "OUT=ROOT/'reports'/'ict3_filter_audit'/'canonical_short'")
one("ev=evidence()",'''ev={r['date']:(r['best'],'independent Dukascopy H1 alignment') for r in json.loads(
 (ROOT/'reports'/'eurusd_stoch_london_ny_clock_audit'/'clock_by_date.json').read_text(encoding='utf8'))
 if r['status']=='ALIGNED_H1'}''')
assert x.count("('verified','fixed_plus2','seasonal_plus2_plus3')")==2
x=x.replace("('verified','fixed_plus2','seasonal_plus2_plus3')","('verified',)")
one("hit=None; prior=Counter(); maturity=ny+7200; active=None","hit=None; prior=Counter(); maturity=ny+7200; active=None; fvg_retest=False")
one("  enriched=enrich(active,stamp)","  fvg_retest=True\n  enriched=enrich(active,stamp)")
one("if hit is None:return {'classification':'NO_FVG_RETEST_DEFENSE_WITHIN_WINDOW','last_state':",
    "if hit is None:return {'classification':'NO_FVG_RETEST_DEFENSE_WITHIN_WINDOW','saw_fvg_retest':fvg_retest,'last_state':")
exec(compile(x,str(S),'exec'),{'__file__':str(S),'__name__':'__main__'})

