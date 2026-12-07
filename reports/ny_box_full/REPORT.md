# Simulación completa EUR/CAD NY-box + addendum de volumen

`OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`. Solo investigación: sin ATR, órdenes, alertas, despliegue, monitoreo/polling ni push a `main`. v1 se conserva inválida; v2 se conserva como pista verificada.

## Reproducción

```
cd C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0
.venv\Scripts\python.exe tools/ny_box_full_history.py
.venv\Scripts\python.exe -m pytest test_ny_box_full.py -q
```

Artefactos: `reports/ny_box_full/{REPORT.md, report.json, manifest.json, sessions.csv}`. El manifest registra archivos fuente `.hc/.hcc`, tamaños y SHA-256; `2026.hcc` queda marcado `LOCKED_BY_TERMINAL` (no se tocó el terminal MT5).

## Cobertura real

Historial nativo FundedNext-Server 3, leído con el adaptador MT5 existente: **72.013 velas M15** y **215.994 M5** (2024-01-01 → 2026-11-24). Huecos: 171 M15 y 180 M5; duplicados: 0. Ticks bid/ask: 673.658 filas, **solo 2026-11-20 → 2026-11-25**; años anteriores `N/A`.

## Pistas (nunca agrupadas)

1. **Verificada:** solo 2 sesiones tienen evidencia fechada de offset (23 y 24 nov, `+7200 s`); 755 exclusiones `UNVERIFIED_BROKER_OFFSET`. No se aplicó el offset de hoy a todo el histórico.
2. **Sensibilidad de historial completo:** escenarios `fixed_plus2` (326 sesiones) y `seasonal_plus2_plus3` (+2 invierno / +3 verano europeo; 367 sesiones), **exploratorios**, elegidos antes de ver resultados y no por rendimiento. Bloques por año en `report.json`. Difieren en el lift en 0,094, así que la conclusión cualitativa no cambia, pero ninguna es una probabilidad NY validada. Exclusiones: `NOT_A_REJECTION_TOUCH` 349/301, `NO_FIRST_TOUCH` 77/83, `MISSING_OPEN_CANDLE` 5/6.

En ambas pistas: A = cierre real de la primera M15 que toca desde abajo, `L = A + 15 min`, grupos disjuntos con/sin ruptura M5 confirmada causalmente por cierre en `(A,L]`, 4 cierres M15 contiguos estrictamente tras `L`, mismas etiquetas y ninguna exclusión por resultado futuro. Todas las fechas están marcadas **retrospectivas**; no hay sesiones posteriores intactas para confirmación.

| Pista | M5 con filtro p(sin ruptura) [IC95] | Sin filtro p | Lift [IC95] |
|---|---|---|---|
| fixed +2 | 0.789 [0.703, 0.855] (n=109) | 0.512 (n=217) | 0.277 [0.176, 0.379] |
| estacional +2/+3 | 0.826 [0.749, 0.884] (n=121) | 0.455 (n=246) | 0.371 [0.279, 0.463] |
| verificada | 1.000 [0.207, 1.000] (n=1) | 1.000 (n=1) | 0.000 (muestra insuficiente) |

Línea base A se reporta por separado en `report.json`. Cobertura, n, conteos BREAK/REJECTION/LATERAL e intervalos Wilson están en `report.json` y `sessions.csv`.

## Simulación paper (separada, bruta)

Cohorte de rechazo M15: entradas válidas 174 (fixed) y 196 (estacional). Entrada al primer open M5 en `L`, stop 1 tick por encima del máximo de la caja, objetivo 2R, máximo 60 min; si el stop se cruza antes de entrar o la geometría es inválida, no hay trade. Media bruta: **0,071 R** y **0,143 R**. Es una **aproximación OHLC de cierre**, sin costos verificados: `spread/comisiones/slippage` no verificables para todo el histórico; los ticks con bid/ask y spread cubren solo 5 días. No es un resultado ejecutable ni una prueba.

## Addendum de volumen (explicación en español)

- **Volumen relativo por vela** (`engine/_volume.py`, fijado en `f453bf2a9d…`): es el volumen de la vela dividido por la media de hasta 20 velas previas; sirve **solo como confirmación**, nunca como señal direccional ni filtro obligatorio. Exige una columna `volume`; aquí mapeo explícitamente `tick_volume` de MT5 (no `real_volume`) y exijo **20 velas previas completas**; sin ellas el dato es `N/A`, no cero.
- **Esfuerzo vs resultado** (`engine/Wyckoff/effort_result.py`): compara la actividad de las últimas 3 velas contra las precedentes. Si el ratio de volumen > 1,5 y el ratio de rango precio < 0,8, marca `effort_without_result`. Es **evidencia a examinar**, no prueba de absorción ni señal de venta.
- **Perfil por precio** (conceptos oficiales de TradingView, enlace en `report.json`): reparte actividad en bins de precio, no en velas. Confirmación: el campo tick de MT5 en EUR/CAD es **actividad de cotizaciones del bróker**, no volumen global FX ni flujo de órdenes comprador/vendedor. El perfil de puntos medios bid/ask con bins de 0,0001 solo es posible en las 2 fechas con ticks: 23 nov 44,6% por encima del máximo (247.942 ticks); 24 nov 0,27% (214.380 ticks). Resto: `N/A`.
- A `L` fijo, sobre las mismas sesiones elegibles y completas: `M5 + volumen` no mejora frente a `M5 solo`. Lift fixed 0,050 [−0,070, 0,169]; estacional −0,012 [−0,115, 0,091]. El umbral 1,0 se fijó desde la regla del repo (media), sin escanear umbrales; dato faltante se trata como no disponible, no como fallo de confirmación; no se usó el trade demo de EUR/CAD como validación.

## Límites

Todo lo anterior es observacional y retrospectivo. Sin ATR, sin inferencia de TP, sin señal operativa, sin optimización posterior al holdout y sin cambios en horarios, MT5, cuentas, Slack ni GitHub.
