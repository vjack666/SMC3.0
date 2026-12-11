"""Verify include_sequence=True vs False changes only the 'sequence' field."""
import sys
sys.path.insert(0, 'C:/Users/v_jac/Desktop/MT5-POI-Compartido/SMC3.0')
sys.path.insert(0, 'C:/Users/v_jac/Desktop/MT5-POI-Compartido/recovery_ict3_historical')
import ict
from replay_historical import load_bars, PROFILE

SYMBOL = 'EURUSD'
C = 1796285700 + 7200
bars = {tf: tuple(load_bars(SYMBOL, tf, C)) for tf in PROFILE}
digits, tick = 5, 1e-5
spreads = tuple((t, 2) for t, _, _, _, _ in bars['M15'][:-1])
history = tuple((tf, (*rows[:-1], (rows[-1][0], 0, 0, 0, 0))) for tf, rows in bars.items())

a = ict.analyze_cached(history, 'M15', C, include_sequence=False, symbol=SYMBOL, digits=digits, tick=tick, spreads=spreads)
b = ict.analyze_cached(history, 'M15', C, include_sequence=True, symbol=SYMBOL, digits=digits, tick=tick, spreads=spreads)

diffs = []
for k in a:
    if k == 'sequence':
        continue
    if a[k] != b[k]:
        diffs.append(k)
print('Fields differing besides sequence:', diffs)
print('sequence equal:', a['sequence'] == b['sequence'])
