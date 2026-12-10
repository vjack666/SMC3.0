# MASTER SPEC — línea base ICT 3.0 M15

**Canónico:** [plan maestro](00_PLAN_TRABAJO_ICT3.md); los estados de prueba/operación se mantienen en [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md). La línea base del 07-12 es antecedente de esta revisión documental.

## Propósito

Esta especificación consolida la arquitectura y los límites de evidencia del
checkout `consolidate/ict3-20261207`, en `d6ed98d0368a7bf20a456ffebd8b5799f87b0e11`.
Describe un observador de mercado de solo lectura; no diseña ni autoriza un
sistema de ejecución.

La consolidación documental contrasta, sin fusionarlos como evidencia del mismo
estado, estos antecedentes:

- `fix/ict3-m15-only-integration-20261206` en `bd988ae`;
- `origin/fix/ict3-m15-causal-lifecycle-20261204` en `1067101`;
- documentación semanal exclusiva registrada en `cb992fa`.

## Contrato vigente

1. El perfil ICT activo es `D1`, `H4`, `H1`, `M15`.
2. M15 es la autoridad para observar ruptura, POI y retest.
3. Solo una vela cerrada puede confirmar o invalidar estado.
4. La asociación causal conserva el primer POI apto; zonas confirmadas después
   no lo reemplazan.
5. Las ventanas 4/8/16/32 son observacionales; no son una caducidad aprobada.
6. `entry_authorized` es siempre `false`.
7. `mode` es siempre `OBSERVE_ONLY_NO_ORDER`.
8. M5/M1 puede aparecer en módulos y payloads heredados, pero no se solicita en
   el productor M15 activo ni constituye confirmación vigente.
9. Sin fuente real reproducible no hay afirmación de rentabilidad, cobertura
   histórica o desempeño.

## Documentos canónicos

- [ARCHITECTURE.md](ARCHITECTURE.md)
- [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md)
- [DATA_AUDIT.md](DATA_AUDIT.md)
- [DEPENDENCY_MAP.md](DEPENDENCY_MAP.md)
- [DETECTOR_AUDIT.md](DETECTOR_AUDIT.md)
- [Contrato de memoria](../CONTRATO_MEMORIA_IA.md)
- [Grafo de trazabilidad](../AI_MEMORY_GRAPH.md)
- [Bitácora IA](BITACORA_IA.md)

## Fuera de alcance

- Enviar, modificar o cancelar órdenes, cuentas, posiciones o deals.
- Convertir stop, objetivo, R o contacto de retest observacionales en reglas de
  entrada.
- Relabelar Dukascopy D1/H4/H1 como MT5 M15.
- Tratar simulaciones sintéticas o snapshots parciales como cobertura real.
- Presentar una prueba histórica o un worker existente como operación activa
  actual sin una comprobación independiente.

## Requisitos y estado

| Requisito | Estado | Evidencia actual |
| --- | --- | --- |
| Perfil D1/H4/H1/M15 | IMPLEMENTED | `ict.py: PROFILE` |
| Corte con velas cerradas | IMPLEMENTED | `closed_frame()` y tests ICT3 |
| Identidad causal del POI | IMPLEMENTED | `ict3_link.py` |
| Máquina de estados M15 4/8/16/32 | IMPLEMENTED | `ict3_link.py` |
| Observe-only sin autorización | IMPLEMENTED | `ict3_contract.py` |
| Compatibilidad histórica M5/M1 separada del flujo activo | PARTIAL | existe en `ict3_confirm.py`; las pruebas activas no deben presentarla como confirmación |
| Cobertura real MT5 M15 reproducible | INSUFFICIENT_EVIDENCE | no hay inventario raw verificable |
| Verificación integral | VERIFIED por revisión | CI PR #2 success; ausencia ICT2 fue bloqueo del worktree histórico; no acredita runtime local |
| Entrada, stop, target y expiry ejecutables | NOT_STARTED | no forman parte del contrato observe-only |

## Criterio de cierre

Una afirmación puede pasar a `VERIFIED` solo con evidencia reproducible del
checkout vigente. La certificación `OPERATIONAL` además requiere una observación
fresca del terminal, el proceso y el feed configurado. Mientras falte una de las
dos, debe conservarse el estado conservador.

## Reglas complementarias del 09-12-2026

Las sesiones ICT3 usan MT5 para 31 instrumentos y Dukascopy únicamente para UKOUSD/USOUSD (Brent/WTI), conforme a la ruta de proveedor aprobada; cada feed conserva su propio reloj, procedencia, frescura y prueba de vela cerrada. No usar Dukascopy para sustituir precios MT5 en los otros 31 instrumentos. Universo solicitado actual 33; el estudio de 26 es histórico. Separar PASS técnico de cobertura FULL y procedencia de publicación. ChatGPT coordina, Hermes inactivo. La simulación hipotética de riesgo será independiente del contrato observe-only.
