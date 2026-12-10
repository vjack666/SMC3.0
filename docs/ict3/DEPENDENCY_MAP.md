# Mapa de dependencias ICT 3.0

**Canónico:** [plan maestro](00_PLAN_TRABAJO_ICT3.md), [estado](IMPLEMENTATION_STATUS.md). Restricciones del worktree del 07-12 son históricas.

## Flujo principal

```text
MT5 terminal/feed
└── diario.py
    └── ict.py
        ├── daily_break_studies()
        └── ict2 canonical feed
            └── ict3_link.py
                ├── causal POI
                └── M15 lifecycle
                    └── ict3_contract.py
                        └── /api/ict
                            └── app.js
```

## Dependencias

| Dependencia | Downstream | Estado | Restricción |
| --- | --- | --- | --- |
| Terminal/feed MT5 | `diario.py`, `ict.py` | EXTERNAL | la frescura debe observarse en cada corrida |
| ICT2 `f453bf2` | detectores y objetos canónicos | REQUIRED | `ict.engine()` exige la revisión fijada |
| Velas D1/H4/H1/M15 | estudios diarios y enlace causal | IMPLEMENTED | solo velas cerradas |
| POI causal | estado de retest | IMPLEMENTED | no se sustituye por una zona posterior |
| Contrato observe-only | consumidores HTTP/UI | IMPLEMENTED | sin claves ni autorización de ejecución |
| Compatibilidad M5/M1 | lectura de payload histórico | OPTIONAL/HISTORICAL | no es dependencia del flujo activo |
| Dataset Dukascopy | CI/replay contextual | IMPLEMENTED/PARTIAL | D1/H4/H1 solamente; hashes manifiesto no coinciden |
| Dataset MT5 M15 raw | validación real OOS | INSUFFICIENT_EVIDENCE | bloquea cualquier cobertura estadística |
| OOS sintético | pruebas del protocolo | VERIFIED | no prueba comportamiento con feed real |

## Caminos bloqueados

- Suite integral: verificar ICT2 en cada checkout; ausencia en copia histórica, CI PR #2 success, runtime local pendiente.
- Cobertura real: no hay inventario M15 MT5 reproducible.
- Certificación live: no se observó terminal/feed fresco en esta tarea.
- Ejecución: no implementada y prohibida por el contrato.

## Trabajo pendiente

ICT-01/02 → ICT-03/04 → ICT-05; ICT-03/06 → ICT-07 → ICT-09, ICT-08 en paralelo; ICT-06 → ICT-10 → ICT-11; ICT-12 transversal. Gráficos y replay requieren OHLC reproducible. Ver criterios en el plan.
