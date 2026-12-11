# Estado de implementación ICT 3.0

Fecha de corte: 2026-12-07.

## Vocabulario

- `NOT_STARTED`: no existe implementación.
- `IMPLEMENTED`: existe comportamiento en el checkout.
- `VERIFIED`: existe evidencia reproducible del comportamiento.
- `BLOCKED_BY_ENVIRONMENT`: no puede completarse la verificación en esta copia.
- `INSUFFICIENT_EVIDENCE`: falta evidencia para una conclusión.
- `OPERATIONAL`: estado fresco y observado de la instancia real.

## Estado vigente

| Área | Estado | Evidencia |
| --- | --- | --- |
| Perfil D1/H4/H1/M15 | IMPLEMENTED | `ict.py` declara `PROFILE`; `read_bars` recibe el perfil del flujo ICT |
| Corte de vela cerrada | IMPLEMENTED | `closed_frame()` requiere sucesora y usa timestamps cerrados |
| POI causal M15 | IMPLEMENTED | `associate_pois()` exige `origin_tf=M15`, dirección, confirmación causal e impulso |
| Máquina 4/8/16/32 | IMPLEMENTED | `ict3_link.DEFAULT_OBSERVATION_WINDOWS` |
| Observe-only | IMPLEMENTED | validación de `entry_authorized` y `mode` en `ict3_contract.py` |
| Retest M15 | IMPLEMENTED | contacto de rango sobre la zona causal |
| Confirmación M5/M1 activa | NOT_STARTED | el productor M15 no la solicita; el módulo restante es compatibilidad |
| Stop/target/entry/expiry ejecutables | NOT_STARTED | no pertenecen al contrato activo |
| OOS sintético | VERIFIED | `test_ict3_oos.py`: 18 passed en 2026-12-07 |
| Sintaxis del consumidor JS | VERIFIED | `node --check app.js` terminó sin error en 2026-12-07 |
| Regresión disponible | VALIDATED | pytest: 333 passed, 7 skipped; los siete casos Windows se ejecutaron aparte antes de la última corrección aislada de ICT2 |
| Dataset M15 MT5 reproducible | INSUFFICIENT_EVIDENCE | CSV históricos coinciden con sus hashes, pero su cuenta de origen no está demostrada |
| Frescura live M15 | INSUFFICIENT_EVIDENCE | no se abrió MT5 ni se capturó una nueva vela en esta tarea |
| Rechazo OOS de M5/M1 | VALIDATED | `test_ict3_oos.py` verifica el rechazo en las entradas OOS; no certifica otros flujos |

## Qué no afirmar

- Las suites aprobadas no certifican la operación live ni componentes todavía
  pendientes de integración.
- Una prueba OOS sintética no acredita rentabilidad ni cobertura MT5.
- Campos informativos de stop u objetivo no autorizan órdenes.
- La presencia del código no demuestra que el servidor esté ejecutándose.
