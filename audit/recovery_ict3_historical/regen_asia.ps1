$py = "C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0\.venv\Scripts\python.exe"
$dates = @('2026-12-01','2026-12-02','2026-12-03','2026-12-04','2026-12-07','2026-12-08','2026-12-09','2026-12-10')
foreach ($d in $dates) {
  & $py -u replay_historical.py --session asia --date $d --force 2>&1 | Select-String 'ASIA'
}
