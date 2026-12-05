# Grafo de trading

Nombre de trabajo de Graphify para la historia y memoria de setups de ICT 3.0.
El grafo local indexa código, conexiones y notas. No autoriza operaciones ni
sustituye velas MT5, cortes de sesión o resultados reproducibles. Distinguir
observación, hipótesis y caso confirmado; no tratar una simulación como un fill.

## Caso: confirmaciones y objetivos, 2026-11-27

Validación en servidor local aislado, sin monitor operativo: 33/33 símbolos a
las 10:30 Ecuador, 0 incidencias de contrato, 0 autorizaciones. De los 12
eventos de ese día local, 2 mostraron confirmación M5 y ninguno completó el
plan. En el día del bróker, que incluye la noche anterior en Ecuador, hubo un
caso observable de EUR/AUD (`evt_333fae2e8d213f4c`): TP1 1.64780, TP2 1.64756.
Pruebas automatizadas: 307 en la suite principal y 8 de NY v4 por separado.

- Procedencia: `0670ef835b` es el primer commit visible de estas líneas y tiene
  a `vjack666` como autor y committer. La documentación atribuye a Hermes la
  aplicación y validación de la revisión del Lote 03, no permite identificar
  quién tecleó cada línea. Véase
  [la revisión](docs/ict3/REVISION_LOTE_03_CORRECCIONES_CAUSALIDAD.md).
- `ict.ict_chart`: la lectura en vivo usa el mismo corte M15 cerrado en reloj
  MT5 que el monitor. La lectura histórica respeta el corte solicitado. Ambos
  usan la precisión del instrumento, no un redondeo fijo a dos decimales.
- `ict3_confirm.attach_confirmations`: mantiene separadas defensa y ruptura
  M5, stop informativo y política de objetivos. Una vez conocida la referencia,
  coteja el primer nivel y el siguiente distinto en dirección favorable;
  mantiene TP1 >= 3R, TP2 >= 5R. No duplica niveles ni salta una estructura para
  forzar el R. El ámbito se mantiene en nivel roto y pivotes M5/M1; no se amplía
  la selección a D1/H4 sin definir qué nivel está activo y validarlo en replay.
- `app.js` muestra los dos niveles y sus R por separado.
  `motor_smc/setup_alerts.py` consume esos mismos niveles, sin elegir otros.
  El modo sigue siendo `OBSERVE_ONLY_NO_ORDER`.
- Antes del arreglo, el corte M15 10:30 Ecuador tenía confirmación M5 solo
  hasta 08:35. Prueba de control: GER30 recuperó una defensa con relojes
  alineados; EUR/GBP recuperó su ruptura M5 y el stop de referencia 0.83657
  con precisión nativa. EUR/USD sí defendió a las 09:00 pero no rompió estructura
  M5 antes de que se invalidara su FVG a las 09:45. Son observaciones, no
  recomendaciones ni operaciones ejecutadas.
- Regresión de objetivos: un nivel a 3.5R más otro a 5.5R satisface la regla;
  un único nivel a 5.5R no. Ver `test_ict3_confirm.py`,
  `test_ict3_cutoff_asof.py`, `test_ict3_replay_causal.py` y
  `test_setup_alerts.py`.

El relato de un caso debe anclarse por símbolo, fecha, zona e ID estable si
existe. Registrar tanto el cambio como los casos que no lo sostienen. No
guardar credenciales, datos de cuenta, tickets ni históricos masivos.

## Regla ejecutable ICT3-CONT-v1: compra y venta de continuación

Fuente canónica: `ict3_rules.decision_trace`. Graphify conserva el porqué y los
casos de control; jamás ejecuta reglas. Cambios posteriores requieren versión y
replay comparado antes de usar nuevos umbrales.

| Paso | Si cumple | Si no cumple |
|---|---|---|
| Dirección y nivel | Compra si ruptura del PDH; venta si ruptura del PDL. | Esperar, no cambiar de lado automáticamente. |
| Aceptación M15 | Continuar solo con ruptura aceptada al cierre. | Esperar; barrido o mecha solos no son continuación. |
| Zona causal | Seguir el FVG/OB principal del impulso; conservar alternativas con su identidad. | Esperar; una zona dibujada no confirma una entrada. |
| Retorno | Observar toque/retest del POI principal, después de su confirmación. | Esperar; no perseguir el desplazamiento. |
| M5 | Datos al mismo corte, defensa y cierre que rompa estructura en esa dirección. M1 es opcional. | Mostrar por separado el primer requisito pendiente. |
| Stop | Invalidez estructural del lado correcto, sin sustituirla por ATR. | Sin unidad de riesgo válida, no completar. |
| Objetivos | Primer y segundo nivel distintos; TP1 >= 3R y TP2 >= 5R. | Mostrar estructura confirmada y objetivo pendiente sin mover el stop ni saltar niveles. |

Un expediente invalidado permanece cerrado; una zona alternativa no lo
rescata ni dispara una orden. El sesgo general y Libro 22 son diagnósticos
separados. La gráfica diaria y el análisis detallado usan la misma confirmación
M5/M1 con el corte y precisión del instrumento, sin modificar alertas o
reglas externas. Todo sigue en modo observación.

Controles del 27 de noviembre: EUR/USD `evt_fecb38d3032593f8` cerró el
expediente de la zona estrecha (1.09477–1.09502); el FVG alternativo
1.09520–1.09609 seguía parcialmente mitigado. EUR/CAD rompió el rango NY
pero no el PDL 1.55801 a las 10:35 EC: sin continuación diaria aceptada.
Fuentes de prueba: `test_ict3_rules.py`, `test_ict3_confirm.py`,
`test_ict3_replay_causal.py`.
