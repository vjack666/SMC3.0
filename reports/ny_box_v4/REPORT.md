# EUR/CAD: simulación causal de la caja de Nueva York, v4

Solo investigación: OBSERVE_ONLY_NO_ORDER. Sin entradas, alertas ni despliegue.

Fechas solicitadas: 2024-01-01 a 2026-11-24.
M15 y M5 son velas de precio Bid aproximado del bróker; no son datos de ejecución Ask.
El archivo inputs.json fija SHA-256 de todos los campos devueltos por MT5 y separa las velas cerradas.
La pista verificada solo usa offset con evidencia fechada previa; las demás son hipótesis de reloj, no replicaciones. Sin holdout prospectivo.

## Reglas fijas
Caja: vela 08:00–08:15 Nueva York. Primera mecha que llega al techo con apertura estrictamente inferior; debe cerrar estrictamente por debajo. A es ese cierre. Si hay un hueco antes, el primer toque es desconocido.
L = A + 15 min. M5 usa cierres A+5, A+10 y L; referencia: último pivote de mínimo adyacente conocido desde la apertura de cada M5, con dos velas derechas cerradas y OHLC consecutivo. La etiqueta mide cuatro cierres M15: L+15, +30, +45, +60, o censura por hueco/fin de sesión. Ruptura = dos cierres consecutivos por encima del techo; si no, rechazo = algún cierre en o bajo el punto medio; resto lateral.
A sin filtro se cuenta aparte con cierres A+15…A+60, no comparte la etiqueta de L.
Volumen relativo = tick_volume de rechazo / media de 20 M15 previas contiguas. No es volumen global. >1 vs ≤1 solo dentro de M5 disparado, no contra su grupo padre. Esfuerzo usa 20 M5 ya cerradas a L, sin usarlo como disparador.

| Reloj | M5 disparado, sin ruptura | M5 no disparado, sin ruptura | Diferencia [IC95] | Vol >1 | Vol ≤1 | Dif. volumen [IC95] |
|---|---:|---:|---:|---:|---:|---:|
| verified | 1/1 (100.0%) | 1/1 (100.0%) | +0.0 pp [-79.3, +79.3] | 1/1 (100.0%) | 0/0 (N/D) | N/D |
| fixed_plus2 | 78/96 (81.2%) | 131/229 (57.2%) | +24.0 pp [+13.1, +33.3] | 46/51 (90.2%) | 32/45 (71.1%) | +19.1 pp [+3.3, +34.6] |
| seasonal_plus2_plus3 | 95/110 (86.4%) | 128/256 (50.0%) | +36.4 pp [+26.6, +44.4] | 78/88 (88.6%) | 17/22 (77.3%) | +11.4 pp [-3.7, +32.7] |

IC Wilson-Newcombe nominales para grupos disjuntos, no corregidos por dependencia temporal. N/D no es cero. Cohortes exploratorias parcialmente superpuestas, no agrupar.

## Paper, simulación separada
Selección por primer rechazo conocido en A y reglas conocidas a L; no selecciona con la etiqueta futura. Acceso al open exacto M5 de L como aproximación Bid. Stop a un tick sobre la caja; veto si una M5 entre A y L ya lo alcanzó o si faltan datos/geometría válida. La mecha de la propia señal (antes de A) no es causalmente un veto retrospectivo.
Objetivo 2R; stop primero en vela ambigua; si abre más allá del stop, salida adversa al open. Salida en close de L+60 si no se resolvió antes. No se rellena un hueco de datos ni se cruza medianoche del bróker. Beneficio en R del riesgo inicial. Costes supuestos resta fija en pips, no spread/slippage realizado ni regla Ask. No hay resultado neto verificable.

| Reloj | Estrategia | Oportunidades | Entradas | Resueltas | Bruto R medio | 0,5 pip | 1 pip | 2 pips |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| verified | baseline | 2 | 2 | 2 | 2.000 | 1.957 | 1.915 | 1.830 |
| verified | m5_fire | 1 | 1 | 1 | 2.000 | 1.955 | 1.910 | 1.820 |
| verified | m5_no_fire | 1 | 1 | 1 | 2.000 | 1.960 | 1.920 | 1.840 |
| verified | m5_volume_gt_one | 1 | 1 | 1 | 2.000 | 1.955 | 1.910 | 1.820 |
| verified | m5_volume_lte_one | 0 | 0 | 0 | N/D | N/D | N/D | N/D |
| fixed_plus2 | baseline | 326 | 134 | 134 | -0.112 | -0.194 | -0.276 | -0.440 |
| fixed_plus2 | m5_fire | 96 | 82 | 82 | -0.184 | -0.250 | -0.316 | -0.447 |
| fixed_plus2 | m5_no_fire | 230 | 52 | 52 | 0.002 | -0.106 | -0.213 | -0.428 |
| fixed_plus2 | m5_volume_gt_one | 51 | 46 | 46 | -0.042 | -0.100 | -0.159 | -0.277 |
| fixed_plus2 | m5_volume_lte_one | 45 | 36 | 36 | -0.366 | -0.440 | -0.515 | -0.665 |
| seasonal_plus2_plus3 | baseline | 366 | 153 | 153 | 0.108 | 0.034 | -0.040 | -0.188 |
| seasonal_plus2_plus3 | m5_fire | 110 | 87 | 87 | 0.002 | -0.049 | -0.100 | -0.202 |
| seasonal_plus2_plus3 | m5_no_fire | 256 | 66 | 66 | 0.247 | 0.143 | 0.039 | -0.170 |
| seasonal_plus2_plus3 | m5_volume_gt_one | 88 | 68 | 68 | 0.018 | -0.033 | -0.084 | -0.185 |
| seasonal_plus2_plus3 | m5_volume_lte_one | 22 | 19 | 19 | -0.054 | -0.106 | -0.159 | -0.263 |

Detalle: report.json y sessions.csv contienen cuentas, IC, exclusiones, censura, bloques por año y tiempos exactos. No usar para operar.
