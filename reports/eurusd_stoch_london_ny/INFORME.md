# EUR/USD M15 — Estocástico de contexto, Londres → Nueva York

**Resultado:** no hay evidencia suficiente para añadir el 14-3-3 como filtro del motor. El replay es observacional y no calcula ganancias, pérdidas ni entradas.

- Periodo analizado: 27-nov-2024 a 26-nov-2026. Descarga MT5: 50.795 M15 y 530 D1, incluyendo calentamiento. 522 fechas laborables candidatas. El día de referencia (27-nov-2026) queda fuera.
- 4 fechas con prueba fechada del reloj del bróker, ninguna apta para el contraste principal: 23-nov tuvo eventos de ambos lados, y 24–26 nov no dieron evento de Londres sobre PDH/PDL antes de NY. Las otras 518 no se certifican con esas pruebas.
- Aperturas: Londres 08:00 local y Nueva York ICT 08:00 local, no NYSE. Primeras M15 solo al cierre. Caja de Londres para comparar: hasta apertura NY, no hasta las 17:00 de Londres, que solapan NY. Estudio primario al mediodía de NY; cortes descriptivos adicionales a las 17:00 locales de cada plaza.
- El informe por día marca si el alto/bajo previo quedó dentro de la vela, si hubo barrido, ruptura o retesteo, el rango del día acumulado al cierre de la primera M15, y %K/%D antes y después. No usa el máximo/mínimo final como dato previo. Los horarios alternativos se reportan aparte.
- Confirmación = al mediodía NY cerró fuera de la caja de Londres por el lado esperado; adentro cuenta como no confirmado. Se compara cada familia de precio con y sin el contexto del estocástico, no un cruce ni una señal de compra/venta.

## Lectura exploratoria (solo muestra posterior al 1-jun-2026)

| Patrón | Reloj +2 fijo: con / sin | Reloj estacional: con / sin |
|---|---:|---:|
| Barrido | 2/6 vs 11/33 | 0/3 vs 9/34 |
| Ruptura falsa | 0/3 vs 1/7 | 2/3 vs 0/6 |
| Ruptura | 1/1 vs 0/9 | 1/2 vs 2/6 |

La muestra posterior no es validación independiente prospectiva. En falsas rupturas, la dirección de la comparación cambia con el reloj. Los tamaños son demasiado pequeños y los intervalos amplios. No mezclar ambos relojes para inflar la muestra. Como contraejemplo con los dos relojes hipotéticos, el 12-feb-2025 el patrón de falsa ruptura al alza y contexto favorable al giro no impidió el cierre de NY del lado contrario al esperado.

## Caso con reloj documentado

23-nov-2026, hora Ecuador: %K 80,8 antes de Londres (03:00), 71,1 al cerrar su primera M15; antes de NY (08:00), 17,3. Londres barrió el PDH 1,10000 pero también hubo ruptura inicial del PDL 1,09570 justo antes de NY. No usarlo como prueba limpia del filtro: dos lados distintos, y no hubo cuatro velas previas a NY para evaluar ese rompimiento del bajo. La primera M15 de NY cerró en 1,09375. Es un ejemplo de por qué hay que seguir el mismo expediente y no confundir cambio del indicador con cambio validado por precio.

Siguiente mejora: documentar por fecha el reloj del bróker y elegir ejemplos con giros correctos y fallidos para replay visual. No ajustar los umbrales con estos resultados.

Archivos: summary.json (conteos e intervalos), days.json (detalle por fecha y reloj), days.csv (resumen), protocol.json (reglas y cortes).