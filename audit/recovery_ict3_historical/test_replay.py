import sys
sys.path.insert(0, 'C:/Users/v_jac/Desktop/MT5-POI-Compartido/SMC3.0')
sys.path.insert(0, 'C:/Users/v_jac/Desktop/MT5-POI-Compartido/recovery_ict3_historical')
import ict
from replay_historical import load_bars, PROFILE, TF_SECONDS, BROKER_OFFSET_SECONDS, ENGINE_REVISION
from pathlib import Path
from datetime import date, datetime, timezone, timedelta
import time

cutoff_utc = int(datetime(2026, 12, 3, 8, 15, tzinfo=timezone.utc).timestamp())
engine_cutoff = cutoff_utc + BROKER_OFFSET_SECONDS
print('cutoff_utc:', cutoff_utc, datetime.fromtimestamp(cutoff_utc, timezone.utc))
print('engine_cutoff:', engine_cutoff, datetime.fromtimestamp(engine_cutoff, timezone.utc))

symbol = 'EURUSD'
bars = {}
for tf in PROFILE:
    rows = load_bars(symbol, tf, engine_cutoff)
    bars[tf] = tuple(rows)
    first = rows[0] if rows else None
    last = rows[-1] if rows else None
    print(tf, ':', len(rows), 'rows, first=', first, 'last=', last)

digits = 5
tick = 10 ** -digits
spreads = tuple((t, 2) for t, _, _, _, _ in bars.get('M15', [])[:-1]) if 'M15' in bars else ()

history = tuple(
    (tf, (*rows[:-1], (rows[-1][0], 0, 0, 0, 0)) if rows else ())
    for tf, rows in bars.items()
)

print('Calling analyze_cached with engine_cutoff=', engine_cutoff, flush=True)
t0 = time.time()
try:
    result = ict.analyze_cached(history, 'M15', engine_cutoff, symbol=symbol, digits=digits, tick=tick, spreads=spreads)
    print('SUCCESS in', round(time.time() - t0, 2), 'seconds')
    print('bias:', result.get('bias'))
    print('status:', result.get('status'))
    print('asof:', result.get('asof'))
    print('latest_closed:', result.get('latest_closed'))
    print('ict3 events:', len((result.get('ict3') or {}).get('events', [])))
except Exception as e:
    print('ERROR:', type(e).__name__, ':', e)
    import traceback
    traceback.print_exc()
