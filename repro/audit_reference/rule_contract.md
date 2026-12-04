# Contrato de reglas de referencia — PKG-10/11

## Alcance y estado

Este contrato separa las reglas expresamente aprobadas de los detalles que todavía requieren aprobación. No define la lógica interna de los detectores ni atribuye significado específico a PKG-10 o PKG-11, porque no se proporcionó una definición aprobada de cada detector. No se consultó código ni documentación del motor.

La solicitud no vino acompañada de un anexo legible en el espacio de trabajo. Por lo tanto, este documento se limita a las reglas explicitadas en la solicitud y a los datos de disponibilidad resumidos en el manifiesto. No hay velas OHLC ni casos etiquetados disponibles en esas evidencias.

## Principios aprobados

| ID | Principio | Límite de interpretación |
|---|---|---|
| R-01 | Los máximos y mínimos se evalúan sin ATR. | No usar ATR ni una normalización derivada de ATR para alterar el criterio. Ventana, agrupación, igualdad, margen y selección de máximos/mínimos siguen pendientes. |
| R-02 | Evaluar el cierre de la vela. | La evaluación se hace sobre una vela cerrada; no se asume un resultado a partir de una vela en formación. Qué precio/cuerpo/cierre constituye cada condición sigue pendiente cuando no esté especificado por caso. |
| R-03 | El retest forma parte de las reglas a probar. | No se fija qué nivel o POI debe retestearse, qué cuenta como contacto, el orden temporal ni cuántas velas pueden transcurrir. |
| R-04 | Conservar el POI. | No se elimina ni se considera consumido por una condición no aprobada. El ciclo de vida exacto y los eventos que permiten modificarlo siguen pendientes. |
| R-05 | Aplicar invalidación por cierre cuando corresponda. | Cuando la invalidación aplique, debe basarse en cierre y no solo en una excursión intravela. Qué detectores/casos la requieren, el límite que debe cerrarse más allá y si basta un cierre siguen pendientes. |

Estos principios no autorizan a completar los vacíos mediante convenciones de mercado, inferencias del nombre del paquete o comportamiento supuesto del motor.

## Definiciones propuestas pendientes de aprobación

Antes de asignar expectativas por caso, aprobar expresamente:

1. La condición de activación y la identidad de cada detector PKG-10 y PKG-11.
2. El marco/lookback y la definición de máximo/mínimo, incluida la igualdad y cualquier tolerancia de precio.
3. La condición de cierre relevante y el momento exacto en que se evalúa.
4. La definición de retest: nivel/POI, zona de contacto, orden, número de retests y ventana temporal.
5. Qué significa conservar un POI, cuándo puede actualizarse/consumirse y cuándo se elimina.
6. Para cada detector, si la invalidación por cierre aplica, qué límite usa y cómo tratar cierres exactamente en el límite.
7. El etiquetado de resultados positivos/negativos y las condiciones para clasificar un caso como frontera.
8. La selección de fechas/barras, el ámbito de los datos por símbolo y timeframe, y cualquier requisito para reproducibilidad.

Hasta que se aprueben, son **propuestas pendientes**, no reglas aprobadas. No se asignará PASS/FAIL ni expectativa positiva/negativa por inferencia.

## Criterios para construir casos reproducibles

- Mantener cada combinación símbolo/timeframe como conjunto independiente; no trasladar una expectativa entre EURUSD y GBPUSD ni entre M15, M5 y D1.
- Registrar la fuente, el intervalo de barras y las velas OHLC exactas para cada caso. No interpolar ni inventar barras.
- Cada caso debe identificar el detector, la secuencia completa necesaria para evaluar máximos/mínimos, cierre, retest, conservación e invalidación cuando aplique, y una expectativa aprobada con su justificación.
- Un caso de frontera requiere una condición límite definida y aprobada; no basta con llamarlo “cercano”.
- Sin OHLC y definiciones de detector aprobadas, el registro es un conjunto de datos candidato, no un caso ejecutable. El manifiesto deja la lista de casos vacía en ese estado.

## Estado de cobertura solicitado

La meta por detector es 10 positivos, 10 negativos y 5 fronteras. A la fecha del manifiesto, el número de casos construidos y evaluables es cero para cada categoría: no hay OHLC disponible en las evidencias revisadas, ni etiquetas/expectativas aprobadas para PKG-10 o PKG-11. Por lo tanto, faltan 10 positivos, 10 negativos y 5 fronteras por detector. Esto indica trabajo pendiente, no evidencia de que los detectores hayan fallado.
