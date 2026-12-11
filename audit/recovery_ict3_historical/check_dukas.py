from pathlib import Path
base = Path('C:/Users/v_jac/Desktop/MT5-POI-Compartido/SMC3.0/datasets/ict3_history_2y_2024-12-09_2026-12-09/2026/12/Dukascopy')
for sym in ['UKOUSD', 'USOUSD']:
    for tf in ['D1', 'H4', 'H1', 'M15']:
        p = base / f'{sym}_{tf}.csv'
        lines = open(p).readlines()
        cols = lines[1].strip().split(',')
        lastcols = lines[-1].strip().split(',')
        print(f'{sym} {tf}: rows={len(lines)-1} first_utc={cols[2]} last_utc={lastcols[2]}')
