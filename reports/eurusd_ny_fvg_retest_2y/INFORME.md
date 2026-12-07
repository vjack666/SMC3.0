# Replay histórico: ruptura PDL, FVG M15 y confirmación M5

**Resultado:** investigación retrospectiva; no valida un cambio en producción. Sin órdenes.

## Qué se buscó

- Cierres nativos MT5 D1/M15/M5/M1. EUR/USD desde 2024-11-27 hasta antes de 2026-11-27; ese caso es de diseño, fuera de muestra. EUR/CAD se contrastó aparte y se excluyeron del 23 al 27 de noviembre de 2026 porque la sesión reciente mencionada no se identificó.
- Sesión ICT 08:00 Nueva York, no la apertura bursátil. Principal: inicio de la ruptura en una de las dos primeras M15 y aceptación por dos cierres antes o a las 08:45. Sensibilidad posterior: 07:30–09:00 Nueva York y aceptación hasta 09:15, marcada como exploratoria.
- Primer FVG bajista principal causal, retesteo y defensa observable hasta dos horas desde apertura. Sin selección por resultado. Regla actual usa toda la evidencia (estructura, stop, dos objetivos); comparaciones solo M5 móvil/fijo son controles, no planes operables.
- Ventana de 60 minutos desde defensa. Entrada aproximada a apertura M5 al cierre que activa cada variante; salida al primer cierre M15 sobre el borde superior o al horizonte. No se usa un stop intrabar ni TP en el simulador: R, cuando existe, normaliza por la referencia estructural congelada a la defensa y no prueba fills. Spreads históricos positivos figuran solo como proxy; cero o ausente no se imputa. No hay comisiones, deslizamiento ni ejecución real.
- La búsqueda de estructuras no se recalibró. M5 móvil/fijo exige el quiebre desde la defensa; la regla canónica admite estructura ya observada desde el retesteo. El tablero activo avanza al cierre M15; el estudio exploró M5 entre cierres, pero los full B aquí se cuentan por separado.

## Resultados por reloj (no sumar escenarios)

| Par | Ventana | Reloj | Días considerados | Sin offset | Sin velas | No elegibles con datos | Casos | A: n / media pips | B: n | Móvil | Fijo | Diferencias móvil/fijo |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EURUSD | estricta | verified | 522 | 518 | 0 | 4 | 0 | 0 / — | 0 | 0 | 0 | 0 |
| EURUSD | estricta | fixed_plus2 | 522 | 0 | 4 | 518 | 0 | 0 / — | 0 | 0 | 0 | 0 |
| EURUSD | estricta | seasonal_plus2_plus3 | 522 | 0 | 4 | 516 | 2 | 2 / +0.15 | 0 | 1 | 1 | 0 |
| EURUSD | amplia | verified | 522 | 518 | 0 | 4 | 0 | 0 / — | 0 | 0 | 0 | 0 |
| EURUSD | amplia | fixed_plus2 | 522 | 0 | 4 | 511 | 7 | 7 / -0.70 | 0 | 3 | 1 | 2 |
| EURUSD | amplia | seasonal_plus2_plus3 | 522 | 0 | 4 | 509 | 9 | 9 / +0.91 | 0 | 4 | 3 | 1 |
| EURCAD | estricta | verified | 518 | 518 | 0 | 0 | 0 | 0 / — | 0 | 0 | 0 | 0 |
| EURCAD | estricta | fixed_plus2 | 518 | 0 | 4 | 512 | 2 | 2 / +41.45 | 0 | 2 | 2 | 0 |
| EURCAD | estricta | seasonal_plus2_plus3 | 518 | 0 | 4 | 514 | 0 | 0 / — | 0 | 0 | 0 | 0 |
| EURCAD | amplia | verified | 518 | 518 | 0 | 0 | 0 | 0 / — | 0 | 0 | 0 | 0 |
| EURCAD | amplia | fixed_plus2 | 518 | 0 | 4 | 507 | 7 | 7 / +7.10 | 0 | 2 | 2 | 0 |
| EURCAD | amplia | seasonal_plus2_plus3 | 518 | 0 | 4 | 506 | 8 | 8 / -4.20 | 0 | 2 | 0 | 2 |

## Casos de control

- EUR/USD 2026-07-01 (estricto, reloj estacional): FVG 1.13752–1.13810. Defensa 08:25 Ecuador. Invalida al cierre de las 08:30. Defensa sola: −5,7 pips brutos; +2,1 a favor y 7,7 en contra antes de salir. B no completó.
- EUR/USD 2026-07-20 (estricto, reloj estacional): FVG 1.14225–1.14281. Defensa 07:50 Ecuador. No invalida en la hora. Defensa sola: +6,0 pips brutos. M5 fijo y móvil coinciden y arrojan −2,7 pips brutos al entrar tarde en esa ventana. B no completó: TP1 <3R.
- EUR/USD 2025-01-10 (ventana amplia): M5 móvil activa en la simulación y el fijo no; la variante móvil marca −16,7 pips brutos. Ejemplo de que la referencia móvil puede cambiar qué se activa, no de superioridad de una variante.
- EUR/CAD 2025-07-03 y 2025-07-28 (estricto, reloj fijo): +49,4 y +33,5 pips brutos con defensa sola; regla completa no entró por objetivo, y estos dos casos dejan de ser elegibles con el reloj estacional. Son ejemplos de histórico, no operaciones de Rubén.

Sin muestra estricta verificada para validar rentabilidad ni una tasa útil. Las cifras dependen del supuesto horario y de pocos eventos; una sesión sin entrada no es pérdida ni ganancia de B. La versión activa se mantiene intacta.

## Evidencia

- En cada carpeta: protocol.json, coverage.json (conteos, huellas y evidencia de reloj), cases.json (vela M15 por vela y traza de pivotes M5) y summary.json.
- casos_elegibles.csv reúne los casos por reloj y ventana; un día puede aparecer más de una vez. Horas mostradas bajo el supuesto de su fila.
- Reproducción de solo lectura desde el proyecto: tools/eurusd_ny_fvg_retest_2y.py. Opciones independientes --eurcad y --wide.
