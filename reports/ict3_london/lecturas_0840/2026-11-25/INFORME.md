# Informe 08:40 · lectura del paquete 08:30 · 2026-11-25

- Modo: **READ_TEST** (`entry_authorized=false`).
- Ruta consultada: `reports/ict3_london/snapshots/2026-11-25/london_0830`.
- Manifiesto leído: https://raw.githubusercontent.com/vjack666/SMC3.0/6ed272685dfc0caca56c31826ec83873563418ef/reports/ict3_london/snapshots/2026-11-25/london_0830/manifest.json
- Commit: `6ed272685dfc0caca56c31826ec83873563418ef`; snapshot_id: `london0830_20261125_1795595400_62f6a581dd`.
- Manifiesto/tokens: remote_ok=True, archivos=204, errores=[].
- Validación remota: status=PASS, ok=True.
- Símbolos: 33 exportados, 33 con prueba M15.
- Publicado: 2026-11-25T16:21:29Z; corte 08:40 Londres: 2026-11-25T08:40:00+00:00 GMT.
- Antes de 08:40: False.
- Veredicto: **READ_TEST_ONLY**.

Regla: la entrega a tiempo solo se acredita en modo `SCHEDULED` si el paquete de la misma
sesión se publicó antes de las 08:40 de Londres y el informe registra que lo leyó con
validación PASS. Esta prueba de lectura no sustituye esa verificación.
