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
| Suite ICT3 completa | BLOCKED_BY_ENVIRONMENT | suite combinada: 236 pruebas PASS; el total requiere restaurar la revisión fijada de ICT2 |
| Dataset M15 MT5 reproducible | INSUFFICIENT_EVIDENCE | no existe inventario raw verificado |
| Frescura live M15 | INSUFFICIENT_EVIDENCE | no se abrió MT5 ni se capturó una nueva vela en esta tarea |
| Rechazo OOS de M5/M1 | NOT_STARTED | `ict3_oos.SECONDS` todavía reconoce M5/M1; el uso permitido debe quedar en D1/H4/H1/M15 |

## Qué no afirmar

- Las 236 pruebas ejecutables que pasaron no certifican los casos bloqueados
  por la dependencia ICT2 ausente.
- Una prueba OOS sintética no acredita rentabilidad ni cobertura MT5.
- Campos informativos de stop u objetivo no autorizan órdenes.
- La presencia del código no demuestra que el servidor esté ejecutándose.
