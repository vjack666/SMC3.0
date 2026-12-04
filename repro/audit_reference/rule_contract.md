# Contrato de reglas de referencia — detectores ICT

## Alcance y estado

El manifiesto identifica detectores implementados en el código y sus referencias. Esa identificación no equivale a una definición aprobada de activación, umbrales, resultados esperados o límites. No se asignan expectativas por inferencia del nombre o del comportamiento interno.

El paquete contiene OHLC para EURUSD y GBPUSD en D1, M5 y M15. Aun así, no hay definiciones aprobadas ni etiquetas independientes suficientes para construir casos evaluables; por eso `cases` permanece vacío en `cases_manifest.json`.

## Principios aprobados

| ID | Principio | Límite de interpretación |
|---|---|---|
| R-01 | Los máximos y mínimos se evalúan sin ATR. | No usar ATR ni una normalización derivada de ATR para alterar el criterio. Ventana, agrupación, igualdad, margen y selección de máximos/mínimos siguen pendientes. |
| R-02 | Evaluar el cierre de la vela. | La evaluación se hace sobre una vela cerrada; no se asume un resultado a partir de una vela en formación. Qué precio/cuerpo/cierre constituye cada condición sigue pendiente cuando no esté especificado por caso. |
| R-03 | El retest forma parte de las reglas a probar. | No se fija qué nivel o POI debe retestearse, qué cuenta como contacto, el orden temporal ni cuántas velas pueden transcurrir. |
| R-04 | Conservar el POI. | No se elimina ni se considera consumido por una condición no aprobada. El ciclo de vida exacto y los eventos que permiten modificarlo siguen pendientes. |
| R-05 | Aplicar invalidación por cierre cuando corresponda. | Cuando la invalidación aplique, debe basarse en cierre y no solo en una excursión intravela. Qué detectores/casos la requieren, el límite que debe cerrarse más allá y si basta un cierre siguen pendientes. |

Estos principios no autorizan a completar los vacíos mediante convenciones de mercado ni comportamiento supuesto del motor.

## Definiciones pendientes de aprobación

Antes de asignar expectativas por caso, aprobar expresamente:

1. La condición de activación y el criterio de aceptación de cada detector incluido en el manifiesto: `swings`, `fvg`, `order_block`, `bos`, `choch`, `break_candles`, `premium_discount`, `swing_protector`, `retest`, `m5_confirmation`, `poi_invalidation` y `expiry_identity`.
2. El marco/lookback y la definición de máximo/mínimo, incluida la igualdad y cualquier tolerancia de precio.
3. La condición de cierre relevante y el momento exacto en que se evalúa.
4. La definición de retest: nivel/POI, zona de contacto, orden, número de retests y ventana temporal.
5. Qué significa conservar un POI, cuándo puede actualizarse/consumirse y cuándo se elimina.
6. Para cada detector, si la invalidación por cierre aplica, qué límite usa y cómo tratar cierres exactamente en el límite.
7. El etiquetado de resultados positivos/negativos y las condiciones para clasificar un caso como frontera.
8. La selección de fechas/barras, el ámbito independiente por símbolo/timeframe y los requisitos de reproducibilidad.

`bos` y `choch` se identifican como implementaciones, pero no se incluyen como criterios aprobados mientras no se apruebe su definición de evaluación.

## Criterios para construir casos reproducibles

- Mantener cada combinación símbolo/timeframe como conjunto independiente; no trasladar una expectativa entre EURUSD y GBPUSD ni entre M15, M5 y D1.
- Registrar la fuente, el intervalo de barras y las velas OHLC exactas para cada caso. No interpolar ni inventar barras.
- Cada caso debe identificar un detector del manifiesto, la secuencia completa necesaria para evaluar sus condiciones y una expectativa aprobada con justificación.
- Un caso de frontera requiere una condición límite definida y aprobada; no basta con llamarlo “cercano”.
- La disponibilidad de OHLC no sustituye la aprobación de las definiciones y etiquetas. Hasta entonces, el manifiesto conserva `cases: []`.

## Cobertura

La meta por detector es 10 positivos, 10 negativos y 5 fronteras. La cobertura construida y evaluable es cero para cada categoría: los datos OHLC están disponibles, pero las definiciones de aceptación, expectativas etiquetadas y límites de frontera aún no están aprobados. Esto indica trabajo pendiente, no evidencia de que los detectores hayan fallado.
