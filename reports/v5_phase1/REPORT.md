# v5 Fase 1 — estudio de zonas D1/H4 en EUR/CAD

`OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`. Solo investigación: sin M15/M5, volumen, reglas de trade, TP, despliegue ni órdenes.

## Reutilización y verificación previa

No se encontró ningún análisis/captura aislada de v5 en el repo ni en el workspace de Hermes, así que **no se sobrescribió ni duplicó ninguna corrida en curso**. Se reutilizaron los detectores verificados del repo fijado en `f453bf2a9d…`: `detectors/fvg.py`, `detectors/ob.py` y `tools/swing.py` (`_swing_points`, lookback D1=30 / H4=20). La lógica causal nueva está en la plantilla reutilizable `v5_zone_core.py`.

## Reproducción

```
cd C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0
.venv\Scripts\python.exe tools/v5_phase1_zones.py
.venv\Scripts\python.exe -m pytest test_v5_zones.py -q
```

Artefactos: `reports/v5_phase1/{report.json, zones.csv, visits.csv}`.

## Cobertura

Historial MT5 FundedNext, reloj broker crudo (+2 h, sin conversión de sesión): **752 velas D1** y **4.513 H4** (2024-01-01 → 2026-11-24). Se registró el primer instante en que cada nivel/zona fue conocible: cierre de la vela para FVG/OB; pivot + lookback para swings; cierre de la vela previa para PDH/PDL. Total zonas 12.365; visitas 10.076. Excluidas: 289 sin visita y 2.303 ventanas incompletas.

Tipos separados: PDH/PDL, swing highs/lows D1, FVG y OB D1; FVG y OB H4 con solapamiento contra zonas/niveles D1.

## Reglas congeladas antes de mirar resultados

- **Fill previo a la visita:** `INTACT` / `PARTIAL` (penetración ≥25% desde el borde lejano) / `FILLED` (borde lejano alcanzado).
- **Reacción:** en las siguientes **3 velas cerradas del mismo TF**, si el cierre vuelve al menos el 50% del ancho de la zona hacia el borde lejano → `REACTION`; si no → `NO_REACTION`; ventana incompleta se separa. Sin escaneo de umbrales.
- **Grupos:** con/sin solapamiento D1, y `INTACT` vs `PARTIAL/FILLED`, con n, conteos e intervalos Wilson 95%.

## Hallazgos

- Solapamiento D1 en zonas H4: P(reacción) `0.629` [0.619, 0.640] (n=7.822) frente a sin solapamiento `0.578` [0.550, 0.604] (n=1.276). Diferencia ≈`0.052`; intervalos casi no se solapan, pero es observacional.
- En zonas D1 el solapamiento es trivial (toda zona D1 se solapa consigo misma): `n=0` en el grupo sin solapamiento, por lo que **no hay comparación D1 válida**.
- Fill previo D1: `INTACT` `0.649` [0.611, 0.685] (n=624) vs `PARTIAL/FILLED` `0.745` [0.611, 0.845] (n=51); intervalos solapados → sin evidencia clara.
- Fechas posteriores (corte 2025-07-01): D1 `0.663` [0.610, 0.711] (n=335), H4 `0.618` [0.604, 0.633] (n=4.232). Dirección y magnitud similares a la muestra completa: el patrón cualitativo se mantiene, sin validación de trade.

## Límites

Todo retrospectivo; no se afirma probabilidad operativa ni señal. No se tocaron v1-v4, M15/M5, volumen, horarios, MT5, cuentas, Slack ni GitHub. Sin push.
