# ICT3 — reconciliación M15 y causalidad

Fecha de conciliación documental: 2026-12-07.

Fuente comparada:
`origin/fix/ict3-m15-causal-lifecycle-20261204` en `1067101`.

## Hechos conservados

1. El flujo activo consulta D1/H4/H1/M15 y mantiene
   `entry_authorized=false`.
2. No se inventa una ruptura a partir de una primera vela de sesión incompleta.
3. La identidad del POI no depende del índice desplazable del detector.
4. La asociación causal se consolida al cerrar la primera M15 posterior a la
   aceptación y no reemplaza el POI por zonas confirmadas más tarde.
5. Un evento sin POI puede conservar el nivel roto como comparación, pero no se
   convierte en entrada.
6. La falta de historia para reconstruir un evento se reporta; no se inventa
   una transición.
7. El contexto superior adjunto es comparativo y no autoriza trading.
8. El retest M15 es contacto de rango, no una regla final de rechazo, defensa o
   entrada.

## Diferencia respecto al antecedente

El documento original se describía como una rama separada y no desplegada. El
checkout consolidado ya contiene el cambio vigente en `d6ed98d`; por ello no se
conserva esa frase como estado actual.

## Límites

- No se comprobó MT5 ni un despliegue productivo en esta conciliación.
- M5/M1 se conserva en código de compatibilidad histórica, pero no es una
  dependencia ni una autoridad activa.
- La identidad causal no sustituye un journal persistente: si una zona histórica
  desaparece por completo del conjunto canónico, su continuidad completa puede
  requerir persistencia adicional.
- Las 32 velas son una ventana comparativa existente, no una expiración
  normativa.
- La suite integral quedó bloqueada en este worktree por la ausencia del
  checkout fijado de ICT2; no se conserva el conteo histórico `137 passed`
  como resultado actual.
