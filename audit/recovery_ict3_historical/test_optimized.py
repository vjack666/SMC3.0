"""Validate that the optimized one-call adapter produces the same per-frame
marks/latest_closed as the faithful 4-call approach, for EURUSD 2026-12-03."""
import sys
sys.path.insert(0, 'C:/Users/v_jac/Desktop/MT5-POI-Compartido/SMC3.0')
sys.path.insert(0, 'C:/Users/v_jac/Desktop/MT5-POI-Compartido/recovery_ict3_historical')
import ict
import pandas as pd
from replay_historical import load_bars, PROFILE, TF_SECONDS, BROKER_OFFSET_SECONDS, ENGINE_REVISION

SYMBOL = 'EURUSD'
CUTOFF_UTC = 1796285700
ENGINE_CUTOFF = CUTOFF_UTC + BROKER_OFFSET_SECONDS

bars = {tf: tuple(load_bars(SYMBOL, tf, ENGINE_CUTOFF)) for tf in PROFILE}
digits = 5
tick = 10 ** -digits
spreads = tuple((t, 2) for t, _, _, _, _ in bars.get('M15', [])[:-1]) if 'M15' in bars else ()
history = tuple((tf, (*rows[:-1], (rows[-1][0], 0, 0, 0, 0)) if rows else ()) for tf, rows in bars.items())

# Faithful: 4 calls
faithful = {}
for frame in PROFILE:
    faithful[frame] = ict.analyze_cached(history, frame, ENGINE_CUTOFF, symbol=SYMBOL, digits=digits, tick=tick, spreads=spreads)

# Optimized: 1 call for M15 + derive other frames via engine feed
detect_structure, daily, feed, dealing_range, displacement = ict.engine()
frames = {tf: ict.closed_frame(rows, tf, ENGINE_CUTOFF) for tf, rows in history}
decision = pd.Timestamp(ENGINE_CUTOFF, unit='s', tz='UTC')
context_frames = {tf: frames[tf].loc[frames[tf]['closed'] <= int(decision.timestamp())].reset_index(drop=True) for tf in PROFILE}

resM = ict.analyze_cached(history, 'M15', ENGINE_CUTOFF, include_sequence=False, symbol=SYMBOL, digits=digits, tick=tick, spreads=spreads)
derived = {'M15': resM}
for tf in ('H4', 'H1'):
    fr = feed(context_frames, decision, exec_tf=tf, symbol=SYMBOL)
    sf = context_frames[tf]
    relations = {oid for rel in fr.get('relations', []) for oid in (rel['fvg_id'], rel['ob_id'])}
    marks = [ict.zone_payload(obj, sf, relations) for obj in fr['zones'][tf]]
    derived[tf] = {'marks': marks, 'latest_closed': int(sf['closed'].iloc[-1]) if len(sf) else None}
# D1 not in output: feed(frames, ...) as in analyze_cached else-branch
sf = frames['D1']
fr = feed(frames, sf['time'].iloc[-1] if len(sf) else decision, exec_tf='D1', include_sequence=False, symbol=SYMBOL)
relations = {oid for rel in fr.get('relations', []) for oid in (rel['fvg_id'], rel['ob_id'])}
marks = [ict.zone_payload(obj, sf, relations) for obj in fr['zones']['D1']]
derived['D1'] = {'marks': marks, 'latest_closed': int(sf['closed'].iloc[-1]) if len(sf) else None}

ok = True
for tf in PROFILE:
    fm = faithful[tf].get('marks', [])
    dm = derived[tf].get('marks', [])
    same = fm == dm
    fl = faithful[tf].get('latest_closed')
    dl = derived[tf].get('latest_closed')
    print(f'{tf}: marks faithful={len(fm)} derived={len(dm)} equal={same}; latest_closed faithful={fl} derived={dl}')
    if not same or fl != dl:
        ok = False
print('ALL EQUAL:', ok)
