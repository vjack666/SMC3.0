# ICT London Trader | EUR/CAD - v5, fase 2

**Investigación, no señal ni órdenes.** Replay al 24 nov 2026, 18:00 Ecuador (01:00 hora MT5 del 25, offset verificado ese día). EUR/USD H1 queda separado: marca manual FRB 1.09730–1.09758, no FVG confirmado.

## Checklist de las dos aperturas

1. **Antes de Londres:** marcar PDH/PDL, FVG H4 ya confirmados y cercanos. Anotar límites, dirección y si es primer toque o ya fue visitado. D1 es contexto solo si se superpone y estaba vigente. Al cerrar la primera M15 guardar el alto y bajo de esa vela; no confundir su caja con todo Londres.
2. **Al corte de Nueva York:** congelar el alto/bajo que dejó Londres hasta ese instante. Anotar qué hizo con el FVG: no llegó, tocó, cerró de vuelta o atravesó; si el orden no se puede probar, dejarlo ambiguo. No importar el máximo/mínimo de una H4 cuyo cierre queda después del corte.
3. **Después de la primera M15 de cada apertura:** anotar si el cierre rompe el nivel, si lo barre con mecha y retorna, o si queda dentro/sin toque. Después anotar si se sostuvo o regresó. Si aparecen, registrar liquidez, CHoCH, FVG, mitigación y BOS solo cuando se conozcan por cierre. Es una secuencia para estudiar, no para ejecutar.

## Resultado del backtest

Se conservaron los IDs y bordes archivados. De 476 casos ambiguos, 347 se clasificaron con ayuda de M15 (104 rechazos, 205 invalidaciones, 28 penetraciones y 10 sin resolución en tres H4); 83 siguen ambiguos y 46 no tienen ventana H4 completa. Los 25 ya incompletos siguieron incompletos. M15 solo se usó para ordenar eventos: la etiqueta final sigue dependiendo de cierres H4. 4.461 de 4.513 H4 reconciliaron con 16 M15 cerradas, ninguna discrepó en OHLC cuando estaban las 16. Un FVG sin visita archivada no pudo reproducirse con las velas cerradas por su fecha de confirmación.

- Etiquetas D1 heredadas: 24/74 (32,4%) frente a 217/496 (43,8%).
- D1 con reloj causal: 160/356 (44,9%) frente a 81/214 (37,9%); +7,1 puntos, intervalo nominal −1,2 a +15,4. Se reclasificaron 363 contactos al ignorar cierres D1 anteriores a la formación y usar el timestamp de cierre. En el tramo posterior ya inspeccionado: 85/196 (43,4%) vs 32/86 (37,2%). No es prueba independiente.
- Los casos ambiguos no se imputaron. Las cotas extremas y los conteos completos están en report.json. El cambio de signo impide recomendar un filtro por coincidencia D1. El protocolo conserva huecos de sesión, velas sin cierre y empates intrabar como límites.

## Londres → Nueva York: dos ejemplos con reloj verificado

- **23 nov:** Londres hasta el corte NY 1.56934–1.57466; 08:15 Ecuador cerró dentro (1.57095); al cierre de la primera hora NY cerró debajo (1.56918).
- **24 nov:** Londres hasta el corte NY 1.56561–1.57081; 08:15 Ecuador cerró por encima (1.57105); al cierre de la primera hora NY volvió dentro (1.57075). La caja de apertura de Londres fue 1.56561–1.56645 y la de NY 1.57035–1.57114. El corte fue 08:00 Ecuador en esas dos fechas, no se fija como la misma hora en épocas de DST. La referencia Londres coincide con la app en ambas fechas.
- **No hay una tasa Londres→NY validada.** Solo dos fechas con horario broker fechado. No se usan offsets supuestos como evidencia verificada.

## Reproducir

- `python -B tools/v5_phase2_intrabar.py --tests` (8 comprobaciones).
- `python -B tools/v5_phase2_intrabar.py` (requiere el mismo historial MT5; hashes normalizados en el JSON).
- `python -B tools/v5_phase2_london_ny_replay.py` (requiere historial MT5 y, para cotejar la referencia de la app, el endpoint local de aperturas aún sirviendo esas fechas).
- Archivos: `report.json`, `replay.csv`, `london_ny_replay.json`. No se modificó código del servidor, alertas, órdenes ni estudios anteriores.
