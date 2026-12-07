# EUR/USD M15 · Auditoría del reloj y prueba del contexto 14-3-3

## Resultado
Se pudo reconstruir el reloj de 283 fechas laborables de la muestra histórica (27-nov-2024 a 31-dic-2025, 286 candidatas), por alineación independiente. No se propagó el mapa a 2026: el archivo de referencia disponible termina en 2025. Las cuatro fechas de 2026 con medición directa permanecen separadas. No hay evidencia para convertir el estocástico en filtro del motor.

## Evidencia
- Referencia: EUR/USD H1 bid de Dukascopy, hora de apertura UTC, archivo del proyecto verificado contra SHA-256 normalizando solo CRLF. Se usaron sus precios exclusivamente para reconstruir el horario.
- El replay mantuvo los OHLC de MT5. Cada H1 MT5 se reconstruyó de cuatro M15 contiguas. Se probaron desplazamientos de UTC-1 a UTC+5, sobre las mismas horas por fecha, 06:00 a 18:59 UTC. Se exigieron 12 horas, error mediano OHLC ≤1 pip, y ventaja de ≥1 pip y al menos el doble de error frente al siguiente corrimiento.
- 113 días concordaron con UTC+2 y 170 con UTC+3; error mediano 0,175 pips. Tres fechas no alcanzaron el mínimo de horas. No se eligió reloj mirando el resultado del patrón.
- Contexto conservado: PDH/PDL, máximos y mínimos acumulados al corte, primera M15 de Londres y NY ICT, caja pre-NY, barrido/ruptura por cierre/retest, %K/%D y bandas del día previo, cierres por sesión. No se reutiliza el extremo final como predictor. Confirmación = a las 12:00 NY el precio cerró fuera de la caja de Londres por el lado esperado.
- Referencias: [FundedNext, reloj del servidor](https://help.fundednext.com/en/articles/8019672-what-is-fundednext-s-server-time); [Dukascopy, exportación histórica](https://www.dukascopy.com/api/data/get/historical-data-export); [dukascopy-node, marca de tiempo UTC](https://www.dukascopy-node.app/quick-start).

## Comparación: resultado con contexto vs sin contexto en el mismo patrón
| Patrón | Toda la muestra alineada | Desde julio de 2025, en la muestra alineada |
|---|---:|---:|
| Barrido | 2/11 vs 10/53 | 1/3 vs 7/30 |
| Ruptura falsa | 2/6 vs 5/18 | 1/3 vs 5/13 |
| Ruptura | 1/2 vs 6/22 | 0/1 vs 3/10 |

La diferencia en falsas rupturas no se mantuvo en el corte cronológico posterior; no es una prueba prospectiva. En junio–noviembre 2026, el análisis secundario retuvo solo fechas con etiquetas idénticas bajo las dos hipótesis de reloj: de tres rupturas falsas no hubo ninguna con contexto en la comparación estricta, y ninguna confirmó. Esa intersección es descriptiva, no verificación del reloj ni validación (está condicionada al resultado concordante).

## Dos casos del mismo patrón
- 15-ene-2025: Londres rompió al alza y volvió a cerrar dentro. El día previo %K estuvo ≥80 en 26% de velas; en la hora previa a NY cayó 14,0 puntos en tres intervalos M15. Al mediodía NY cerró en 1,02811, por debajo de la caja pre-NY (1,02934–1,03174): giro confirmado en el corte.
- 12-feb-2025: mismo tipo de falsa ruptura al alza, %K previo >=80 en 33% y caída reciente de 10,9 puntos. Al mediodía NY cerró en 1,03915, por encima de la caja (1,03647–1,03857): desenlace contrario. A las 17:00 NY quedó dentro. En ambos casos el estocástico acompañó el contexto a la apertura, pero no separó los desenlaces.

## Archivos
clock_by_date.json (horas y errores por candidato); replay_with_h1_alignment.json (contexto vela a vela resumido por fecha); holdout_invariant.json (robustez secundaria); summary.json (conteos e intervalos Wilson). Protocolo y reporte inicial se preservan. Sin P&L, órdenes, alertas, cambios del servidor ni publicación externa.
