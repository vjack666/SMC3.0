# Auditoría de detectores y ciclo M15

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

Las utilidades OOS rechazan solicitudes de marcos fuera de D1/H4/H1/M15;
esto no modifica la evidencia histórica ni certifica los demás flujos.

## Gaps confirmados

| Gap | Estado | Implicación |
| --- | --- | --- |
| Ruptura débil y fuerte comparten aceptación | INSUFFICIENT_EVIDENCE | fuerza se informa, no se calibra como ventaja |
| Retest es contacto geométrico | IMPLEMENTED | no equivale a rechazo ni entrada |
| Confirmación final, stop y target | NOT_STARTED | permanecen observacionales o ausentes |
| Expiración del retest | NOT_STARTED | 32 velas es ventana comparativa, no regla |
| Cobertura real M15 | INSUFFICIENT_EVIDENCE | sin estudio estadístico |
| Invariancia integral del sistema | IN_PROGRESS | las pruebas causales pasan; falta certificación operacional y de todos los flujos |
| Exclusión OOS de M5/M1 | VALIDATED | pruebas focalizadas del inventario y replay OOS |

## Evidencia reproducible actual

- El 2026-12-07, con el checkout ICT2 fijado, pytest obtuvo 333 pruebas
  aprobadas y siete omitidas; las siete pruebas Windows omitidas se ejecutaron
  aparte antes de la última corrección aislada del cargador ICT2.
- No se ejecutó MT5 ni se certificó una transición live.
