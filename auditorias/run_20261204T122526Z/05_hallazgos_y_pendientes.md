# Hallazgos y pendientes

## Hallazgos prioritarios

### H-01 — Cobertura insuficiente de detectores

- Evidencia: T06–T12 carecen de OHLC originales, case_id y criterio exacto.
- Impacto observado: no se puede reproducir ni aprobar ningún detector.
- Impacto potencial: riesgo de atribuir precisión a zonas dibujadas o conteos.
- Severidad: ALTA.
- Condición para reabrir: aportar símbolo, TF, corte, OHLC y expectativa independiente por caso.

### H-02 — Secuencia POI incompleta

- Evidencia: T13–T17 carecen de criterio, ventana posterior o secuencia M5 completa.
- Impacto observado: la retención de POI no puede validarse como ciclo completo.
- Severidad: ALTA.
- Condición: capturas previas/posteriores con OHLC y tiempos inequívocos.

### H-03 — Mezcla temporal en evidencias

- Evidencia: existen times distintos entre run_id, captures y health snapshots.
- Impacto observado: dificultad de correspondencia exacta.
- Severidad: MEDIA.
- Condición: normalizar UTC ISO 8601 y definir campo de captura/consulta/análisis.

### H-04 — Autonomía no demostrada

- Evidencia: el POST /api/sync apareció durante una recarga y no existe sesión continua sin intervención.
- Impacto observado: no se acredita actualización autónoma.
- Severidad: MEDIA.
- Condición: ventanas cronometradas sin /api/sync manual y respuesta trazable.

## Pendientes

1. OHLC/ticks originales y reloj broker.
2. Criterios exactos de FVG, OB, BOS/CHOCH, swings y premium/discount.
3. Casos positivos, negativos y frontera con M5 posterior al retest.
4. Ciclo de invalidación, expiración y reemplazo de POI.
5. Captura continúa sin intervención para T22.
6. Ciclo completo de publicación y correspondencia commit/corte para T23/T24.
