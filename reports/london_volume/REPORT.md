# Volumen como contexto · lista completa de símbolos

Fuente: `FundedNext MT5 tick_volume`; regla `data/ict2/engine/_volume.py::volume_confirm (f453bf2a...)`; ventana 20 velas cerradas previas del mismo feed.
Cobertura: 33 símbolos × 6 temporalidades = 198 series; OK 198, N/A 0.
Offset broker actual: 7200s; barras solicitadas por serie: 80; se descartó la vela abierta.
real_volume disponible y verificado: 0 series; resto N/A.

tick_volume mide actividad de cotizaciones de este feed. No es volumen negociado, ni compras/ventas,
y el color de la barra no prueba quién dominó. Los ratios son relativos por símbolo/temporalidad;
no se comparan volúmenes brutos entre símbolos. Es un filtro de contexto, no una entrada ni un veto.

## Cobertura por temporalidad

| TF | OK | N/A |
|---|---:|---:|
| D1 | 33 | 0 |
| H4 | 33 | 0 |
| H1 | 33 | 0 |
| M15 | 33 | 0 |
| M5 | 33 | 0 |
| M1 | 33 | 0 |

## Etiquetas de contexto

- `NEUTRAL_CONTEXT`: 56
- `PRICE_DOWN_DECLINING_TICK_ACTIVITY`: 2
- `PRICE_DOWN_RISING_TICK_ACTIVITY`: 53
- `PRICE_UP_DECLINING_TICK_ACTIVITY`: 7
- `PRICE_UP_RISING_TICK_ACTIVITY`: 80

## Ejemplos que aporta contexto

- NZDCAD M15: ratio=1.132932, trend=FALLING, label=PRICE_UP_DECLINING_TICK_ACTIVITY, reaction=INSIDE_PRIOR_RANGE, body/range=0.835714.
- USDCAD M15: ratio=1.021398, trend=FALLING, label=PRICE_DOWN_DECLINING_TICK_ACTIVITY, reaction=BELOW_PRIOR_RANGE, body/range=0.777778.
- XAUUSD H4: ratio=1.070678, trend=FALLING, label=PRICE_DOWN_DECLINING_TICK_ACTIVITY, reaction=BELOW_PRIOR_RANGE, body/range=0.762067.

## Ejemplos que no aporta contexto

- EURUSD D1: ratio=0.98877, trend=RISING, label=NEUTRAL_CONTEXT, reaction=INSIDE_PRIOR_RANGE, body/range=0.77619.
- EURAUD M1: ratio=1.24303, trend=FLAT, label=NEUTRAL_CONTEXT, reaction=INSIDE_PRIOR_RANGE, body/range=0.650485.
- EURCAD M15: ratio=1.139053, trend=FLAT, label=NEUTRAL_CONTEXT, reaction=INSIDE_PRIOR_RANGE, body/range=0.183908.

Sin ATR, órdenes, alertas ni despliegue. Sin publicación.
