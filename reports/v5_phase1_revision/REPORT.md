# v5 Phase 1 revisión — EUR/CAD, H4 FVG-only

`OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`. Investigación local; no M15/M5, volumen, entradas, stops, targets, órdenes, despliegue ni push. Los informes anteriores (`reports/v5_phase1`, `ny_box_full`, `ny_box_v2`) quedan intactos.

## Qué se corrigió

El informe anterior agrupaba tipos de zona H4 y visitas repetidas, permitía contar como "rechazo" un cierre más profundo dentro de la zona y consideraba solapamiento D1 sin verificar que la zona D1 estuviera aún activa. Su 62,9% vs 57,8% **no es un hallazgo FVG-only** y no se reutiliza como tal.

Correcciones congeladas antes de correr:
- Solo **FVG H4** construidas con tres velas H4 contiguas y cerradas; se guardan los tres timestamps de formación, dirección, límites, ancho en pips y confirmación (cierre de la tercera).
- D1 FVG, D1 OB, PDH/PDL y swings D1 confirmados siguen **etiquetados por separado**; PDH/PDL y swings se usan solo como proximidad, nunca como solapamiento de zona.
- Un nivel/zona D1 cuenta como solapamiento activo solo si ya era conocible en el contacto y ningún cierre D1 anterior rompió su borde lejano. Se registran también los solapamientos de precio con zonas D1 inactivas.
- Regla de resultado con precedencia: `AMBIGUOUS` > `INVALIDATION` (cierre más allá del borde lejano) > `DEEPER_PENETRATION` (cierre más allá del punto medio) > `REJECTION` (cierre a favor a distancia mitad del ancho desde el borde de aproximación) > `UNRESOLVED`. Ventana: **3 velas H4 cerradas después de la vela de contacto** (la vela de contacto no cuenta). Un contacto cuya vela abarca ambos bordes se marca ambiguo.

## Reproducción y artefactos

```
cd C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0
.venv\Scripts\python.exe tools/v5_phase1_revision.py
.venv\Scripts\python.exe -m pytest test_v5_revision.py -q
```

`reports/v5_phase1_revision/{REPORT.md, report.json, zones.csv, visits.csv, template_fields.json}`. Plantilla reutilizable: `v5_revision_core.py`; campos definidos en `template_fields.json`.

## Cobertura y reconciliación

MT5 FundedNext, reloj broker crudo +2 h; 752 velas D1 y 4.513 H4 (2024-01-01 → 2026-11-24); detectores verificados `f453bf2a…`. FVG H4: **751** (warm-up: índice 2, tres velas contiguas). Primeros contactos: **732**; sin contacto: 19.

Del informe original: 12.076 visitas agrupadas, tasa 0,629. Revisión: 732 contactos FVG-only → 476 ambiguos, 25 incompletos, **231 utilizables** para tasas. No son muestras comparables.

## Resultados (FVG-only, primeros contactos)

| Grupo | n | Rechazos | P(rechazo) [IC95 Wilson] |
|---|---|---|---|
| Con solapamiento D1 activo | 27 | 14 | 0.519 [0.340, 0.693] |
| Sin solapamiento D1 activo | 204 | 127 | 0.623 [0.554, 0.686] |
| Diferencia | — | — | −10,4 pp [−30,4, +9,6] |

Por dirección (solo con solapamiento, muestras pequeñas): LONG 6/14 = 0.429 [0.214, 0.674]; SHORT 8/13 = 0.615 [0.355, 0.823]. `INTACT` 141/231 = 0.610 [0.546, 0.671]; `PARTIAL/FILLED` sin muestra utilizable. Visitas con solapamiento de precio D1 ya inactivo: 722 (registradas, no contadas como activas). Grupos por mes en `report.json` para detectar agrupación de fechas.

Fechas posteriores al 2025-07-01 (ya inspeccionadas antes): con solapamiento 4/8 = 0.500 [0.215, 0.785]; sin solapamiento 68/111 = 0.613 [0.516, 0.695]; diferencia −11,3 pp [−47,1, +24,6]. Muestra demasiado pequeña para confirmar o refutar.

**Conclusión honesta:** la revisión no reproduce una ventaja del solapamiento D1 activo; la diferencia observada es negativa e incierta (intervalo cruza cero). El resultado es observacional.

## Ejemplos vela a vela

| Caso | ID | Dir. | Zona low–high | Confirm → contacto | Fill previo | Solape D1 activo | Resultado |
|---|---|---|---|---|---|---|---|
| Rechazo alcista | z_419cba18272e | LONG | 1.46617–1.46694 | 1705104000 → 1705276800 | INTACT | no | REJECTION |
| Rechazo bajista | z_98a82c0cb0da | SHORT | 1.46202–1.46451 | 1706227200 → 1706227200 | INTACT | sí | REJECTION |
| Penetración | z_5e78b5c1cf1e | SHORT | 1.48259–1.48438 | 1716595200 → 1716768000 | INTACT | no | DEEPER_PENETRATION |
| Invalidación | z_f4d8ce187e3c | LONG | 1.44933–1.45160 | 1707854400 → 1707854400 | INTACT | no | INVALIDATION |
| Solape D1 inactivo | z_536ee002d07e | LONG | 1.45791–1.45882 | 1704384000 → 1704398400 | INTACT | no (2 zonas inactivas) | AMBIGUOUS |
| Incompleto | z_f7a2f4461623 | SHORT | 1.46157–1.46494 | 1711670400 → 1711713600 | INTACT | no | INCOMPLETE |

Los valores `max_penetration`, `max_excursion_away` y `event_time` de cada caso están en `visits.csv`.

## Próximo estudio Londres → Nueva York (solo esquema)

Al corte de las 08:00 Nueva York (ZoneInfo, DST por día) estarían disponibles: PDH/PDL del día anterior, swing highs/lows D1 confirmados, FVG/OB D1 conocibles hasta ese instante y el máximo/mínimo de la sesión de Londres hasta el corte. Se compararía qué de ese inventario explica el primer contacto de la caja NY; el resultado intradía, M15/M5, volumen y órdenes quedan para una fase posterior.

## Límites

Sin ATR, sin inferencia de TP, sin señal operativa. Sin push ni cambios en MT5, cuentas, horarios ni GitHub.
