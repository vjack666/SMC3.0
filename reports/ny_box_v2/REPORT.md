# NY-box EUR/CAD — v2 corregida (research only)

`OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`, sin ATR, sin órdenes, alertas, despliegue ni push a `main`. v1 se conserva pero su comparación 21.4% vs 71.4% está marcada inválida en `../ny_box_backtest/INVALIDADO.md`.

## Reproducción

```
cd C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0
.venv\Scripts\python.exe tools/ny_box_backtest_v2.py
.venv\Scripts\python.exe -m pytest test_ny_box_v2.py -q
```

Artefactos: `reports/ny_box_v2/{REPORT.md, report.json, eurcad_v2.csv, nov24_replay.json}`.

## Correcciones aplicadas

1. **Reloj:** el timestamp MT5 es la APERTURA de la barra; el cierre se deriva como `time + periodo`. El offset broker se acepta **solo** si existe evidencia con fecha: dos `freshness_report.json` de snapshots (2026-11-23 y 2026-11-24) dan `+7200 s`; el tick actual coincide. No se aplicó `+2` al resto del histórico: **754 sesiones se excluyeron como `UNVERIFIED_BROKER_OFFSET`**. DST se resuelve por `America/New_York` y se excluyen días de transición.
2. **Regla M5 congelada:** se usan solo primeros contactos que son rechazo (`close < high` de la caja). `A` es el cierre real de la primera M15 que toca desde abajo; `L = A + 15 min`, fijo. El filtro dispara si algún **cierre M5** en `(A,L]` queda por debajo del último swing low M5 **confirmado antes de esa vela** (pivote = mínimo menor que sus dos vecinos, confirmación tras 2 velas cerradas). Sin señales previas a A, simultáneas con A, ni ventanas que se muevan con B. Pivotes no disponibles y datos faltantes se separan de los negativos.
3. **Etiquetas:** en ambos grupos se usan los mismos 4 cierres M15 contiguos, estrictamente después de `L`. BREAK = dos cierres consecutivos sobre el máximo congelado; si no, REJECTION = algún cierre en o bajo el punto medio; si no, LATERAL. Ventanas incompletas se marcan aparte. La línea base A se reporta por separado.

## Resultado v2

- Sesiones elegibles 756; con offset verificable 2; filas con primer contacto rechazo 2; excluidas 754.
- Velas M15 71.979 y M5 215.892; huecos 171 y 180.
- Grupo con filtro: **n=0**. Grupo sin filtro: **n=2** (`BREAK 1`, `REJECTION 1`), P(sin ruptura) `0.5`, IC95 Wilson `[0.0945, 0.9055]`; P(rechazo) `0.5`, mismo intervalo.
- Diferencia entre grupos: **no disponible**, porque el grupo con filtro está vacío.
- Cobertura del filtro: retenidas 0, descartadas 2, pivote no disponible 0.
- Línea base A (retrospectiva): `BREAK 1`, `REJECTION 1`, n=2.
- Confirmación en sesiones no inspeccionadas: **ninguna** (`NONE_AVAILABLE_SAMPLE_TOO_SMALL`). El split ya mirado es retrospectivo, no validación fresca.

Replay 24 nov: `13:00Z` real = `15:00` reloj MT5, caja y cierre alineados; es solo fixture de tiempo, no evidencia.

## Por qué difiere de la configuración manual / v1

v1 mezclaba un offset único del día actual con todo el histórico, derivaba la referencia "incondicional" del propio subconjunto condicionado (haciendo idénticas ambas tasas) y usaba una ventana de filtro no fija. v2 separa evidencia de reloj por fecha, usa `L` fijo, pivotes confirmados causalmente y un grupo de referencia independiente. Con la evidencia disponible el muestreo es demasiado pequeño para confirmar nada: no se reporta una comparación numérica nueva.

## Límites

Sin ATR, sin inferencia de TP, sin activación de schedule. No se modificaron v1 ni el gateway de Slack.
