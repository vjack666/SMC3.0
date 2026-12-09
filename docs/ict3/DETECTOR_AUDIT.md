# Auditoría de detectores y ciclo M15

**Línea base:** 07-12. Ver [plan ICT-10/11](00_PLAN_TRABAJO_ICT3.md) y [estado](IMPLEMENTATION_STATUS.md).

## Alcance

Lectura estática y evidencia de pruebas focalizadas sobre `ict.py`,
`ict3_link.py`, `ict3_contract.py` y su compatibilidad histórica en
`ict3_confirm.py`. No se validó una sesión MT5 viva.

## Implementación observada

### Cierre causal

`closed_frame()` requiere una vela sucesora. El productor M15 no puede confirmar
con la vela abierta. Estado: `IMPLEMENTED`.

### Ruptura diaria

El detector distingue barrido, candidato, fallo, aceptación por dos cierres y
pérdida de aceptación. El análisis conserva el nivel, la dirección, la hora y el
vector de fuerza. Estado: `IMPLEMENTED`.

### Identidad POI

`associate_pois()` exige una zona M15 compatible y confirmada dentro del corte
causal. La asociación se realiza al cierre de la primera M15 posterior a la
aceptación y las zonas posteriores no sustituyen la identidad seleccionada.
Estado: `IMPLEMENTED`.

### Retest y observación

`RETESTING_POI` representa primer contacto de rango con la zona; no demuestra
rechazo direccional, defensa ni una entrada. Las ventanas 4/8/16/32 M15 son
observacionales. Estado: `IMPLEMENTED`, con semántica limitada.

### Política observe-only

Los eventos fuerzan `entry_authorized=false` y
`mode=OBSERVE_ONLY_NO_ORDER`. El contrato rechaza claves de ejecución. Estado:
`IMPLEMENTED`.

## Compatibilidad M5/M1

Los módulos históricos todavía conocen M5/M1. En el flujo activo:

- `PROFILE` no los incluye;
- el bloque de carga los marca no usados;
- no se convierten en confirmación ni fallback.

Las utilidades OOS, sin embargo, todavía admiten segundos M5/M1. Es una deuda de
restricción documental/código, no evidencia de que el productor los solicite.

## Gaps confirmados

| Gap | Estado | Implicación |
| --- | --- | --- |
| Ruptura débil y fuerte comparten aceptación | INSUFFICIENT_EVIDENCE | fuerza se informa, no se calibra como ventaja |
| Retest es contacto geométrico | IMPLEMENTED | no equivale a rechazo ni entrada |
| Confirmación final, stop y target | NOT_STARTED | permanecen observacionales o ausentes |
| Expiración del retest | NOT_STARTED | 32 velas es ventana comparativa, no regla |
| Cobertura real M15 | INSUFFICIENT_EVIDENCE | sin estudio estadístico |
| Invariancia integral en el worktree | BLOCKED_BY_ENVIRONMENT | motor ICT2 fijado ausente |
| Exclusión OOS de M5/M1 | NOT_STARTED | no afirmar rechazo automático todavía |

## Evidencia reproducible del corte histórico 07-12

- 18 pruebas OOS pasaron en esta copia el 2026-12-07.
- El corte combinado ejecutó 236 pruebas relevantes con resultado PASS:
  27 causal/replay, 26 seguridad/HTTP/UI y 183 regresiones ejecutables. En ese corte la
  suite completa estaba bloqueada por la ausencia del checkout
  `motor_smc/fuentes/ict2` con la identidad Git exigida.
- No se ejecutó MT5 ni se certificó una transición live.

## Actualización 09-12

CI PR #2 success para su HEAD, sin reejecución aquí. ict3_oos.py en revisión base aún reconoce M5/M1 e inventario default D1/M15/M5/M1: deuda ICT-11. No inferir rigidez definitiva de 15 evaluaciones históricas; comparar razones por versión y denominador con replay causal y perfiles contrafactuales. Simulación de riesgo separada.
