# Arquitectura ICT 3.0 M15

**Canónico:** [plan maestro](00_PLAN_TRABAJO_ICT3.md) y [estado](IMPLEMENTATION_STATUS.md). Arquitectura no equivale a servicio activo.

## Límite

SMC 3.0 observa eventos ICT con datos cerrados. El flujo no envía órdenes,
modifica cuentas ni deriva P&L operativo.

## Flujo

```text
MT5
  -> diario.py / adaptador de lectura
  -> ict.py: D1/H4/H1/M15 y closed_frame()
  -> daily_break_studies()
  -> detector canónico ICT 2.0 fijado
  -> ict3_link.py: POI causal + estados M15
  -> ict3_contract.py: esquema y política observe-only
  -> /api/ict y consumidor app.js
```

`ict3_confirm.py` conserva funciones de compatibilidad para evidencia M5/M1
histórica. El productor M15 activo no adjunta confirmaciones inferiores; su
bloque de carga las reporta como no usadas.

## Componentes

| Componente | Responsabilidad | Estado documental |
| --- | --- | --- |
| `diario.py` | Conexión y lectura MT5 | IMPLEMENTED; frescura dependiente del terminal |
| `ict.py` | Perfil, barras cerradas, estudios diarios y payload | IMPLEMENTED |
| `ict3_link.py` | Asociación causal, retest y ventanas M15 | IMPLEMENTED |
| `ict3_confirm.py` | Compatibilidad histórica de confirmación inferior | IMPLEMENTED, no activo en M15 |
| `ict3_contract.py` | Contrato, validación y claves prohibidas | IMPLEMENTED |
| `ict3_oos.py` | Inventario, partición OOS y reproducción sintética | IMPLEMENTED; cobertura real pendiente |
| `app.js` | Presentación de payload y controles de observación | IMPLEMENTED |
| `motor_smc/fuentes/ict2` | Motor ICT2 fijado por revisión | REQUIRED; ausencia observada en worktree histórico; verificar ICT2 local, CI del PR #2 success |

## Invariantes

- Ninguna vela abierta confirma una transición.
- El corte causal limita los datos visibles a la misma decisión temporal.
- Las ventanas M15 son métricas de observación, no filtros de entrada.
- M5/M1 no son autoridad ni fallback del flujo activo.
- No se toleran claves de ejecución en el contrato.
- `entry_authorized=false` y `OBSERVE_ONLY_NO_ORDER` son obligatorios.

## Límites operacionales

Una arquitectura implementada no equivale a un servicio activo, a un feed sano o
a una nueva vela M15 observada. Para elevar esas afirmaciones a `OPERATIONAL` se
requieren salud del proceso, identidad del feed y evidencia temporal fresca.

## Capa de resultados

MT5 → motor → snapshots Londres/NY → GitHub → auditoría ChatGPT → selección e informes. Los gráficos de velas requieren OHLC MT5 reproducible separado del bundle compacto; chart_objects.json no sustituye velas. Macro se integra en el expediente sin convertirla automáticamente en regla del motor. Ver ICT-03–09.
