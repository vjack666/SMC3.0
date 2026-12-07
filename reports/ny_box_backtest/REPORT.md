# NY opening-range EUR/CAD — backtest offline, sin ATR

Solo investigación. `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`. Sin órdenes, alertas, despliegue ni push a `main`.

## Comando reproducible

```
cd C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0
.venv\Scripts\python.exe tools/ny_box_backtest.py --nov24
.venv\Scripts\python.exe -m pytest test_ny_box_backtest.py -q
```

Salida: `reports/ny_box_backtest/{eurcad_first_touch.csv,report.json,nov24_replay.json}`.

## Fuente y ventana

- Fuente: historial real MT5 local, broker **FundedNext-Server 3**, símbolo **EURCAD**.
- Velas: M15 71.985 y M5 215.911, desde 2024-01-02 hasta 2026-11-24 (cerradas; se excluyó cualquier vela abierta).
- Reloj broker: `+7200 s`, verificado con tick fresco de EURUSD mediante `sesiones.mt5_offset`.
- Sesión: primera M15 desde **08:00 America/New_York** (`ZoneInfo`, DST por día), caja congelada de los máximos/mínimos de esa vela; fin de sesión en medianoche del servidor MT5. Se excluyeron fines de semana y días de cambio DST.
- Huecos detectados: M15 171, M5 180 (muestras en `report.json`). Sesiones elegibles 756; primera ocasión de contacto 675; excluidas 81 (principalmente `NO_FIRST_TOUCH`, sin vela de apertura).

## Etiquetas congeladas antes de mirar resultados

Decisión A = cierre del primer M15 que toca el máximo congelado desde abajo (`open < high`, `high >= high`). Se miran solo los siguientes 4 cierres M15: **BREAK** si dos cierres consecutivos superan el máximo; si no, **REJECTION** si algún cierre está en o por debajo del punto medio; si no, **LATERAL**. Ventanas incompletas se separan, no se etiquetan.

Dev = 2024-01-02 → 2025-09-30; holdout = 2025-10-01 → 2026-11-24.

| Estimador | Dev n / k / p [IC 95% Wilson] | Holdout n / k / p [IC 95% Wilson] |
|---|---|---|
| P(sin ruptura confirmada) = (REJECTION+LATERAL)/elegibles | 415 / 197 / 0.4747 [0.4271, 0.5228] | 260 / 140 / 0.5385 [0.4777, 0.5981] |
| P(REJECTION) | 415 / 179 / 0.4313 [0.3845, 0.4794] | 260 / 127 / 0.4885 [0.4283, 0.5489] |
| P(recupera máximo\|B, 1 h) | 31 / 7 / 0.2258 [0.1139, 0.3981] | 14 / 3 / 0.2143 [0.0757, 0.4759] |
| Referencia incondicional a la misma hora | 197 / 140 / 0.7107 [0.6438, 0.7695] | 140 / 100 / 0.7143 [0.6345, 0.7826] |

B = primer cierre M5 dentro de 15 min que rompe por debajo del swing low M5 previo conocido; horizonte propio de 1 hora; se excluyen casos ya resueltos como BREAK en A. B nunca se usa para etiquetar A. Las cifras son frecuencias observacionales, no probabilidades operativas ni inferencia de trade/TP.

## Replay 24 nov (solo alineación de tiempo)

`08:00 America/New_York` = `13:00Z` (ET -5), codificado en MT5 como `15:00` (`+7200 s`). Caja `1.57114 / 1.57035`, primer contacto `1795528800`. Alineación verificada; `nov24_replay.json` marca `purpose: TIME_ALIGNMENT_ONLY_NOT_PROOF`.

## Límites

- No se reutilizó el código de "app-ict3.0" como repositorio separado: no existe en disco; la definición se tomó de `sesiones.py`/`README.md` del propio repo (marca UI `app-ict3.0` en `index.html`).
- No hay ajuste posterior al holdout; las features candidatas (overshoot, setback, ratios de velas de aproximación, rechazos previos y antigüedad del nivel) quedan en el CSV como exploratorias.
- Sin ATR en ningún cálculo.
