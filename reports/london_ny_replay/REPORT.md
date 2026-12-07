# London Trader ICT · EUR/CAD historical replay

`OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`. Investigación local; sin producción, alertas, órdenes, despliegue ni push. Versiones y reportes anteriores preservados.

## Entrega

Carpeta: `tools/london_ny/` — cuatro scripts por misión:

1. `d1_references.py` — niveles/zonas D1 por corte.
2. `h4_fvgs.py` — FVG H4, contactos y solapamiento D1 activo.
3. `quantify.py` — seis respuestas del checklist por sesión.
4. `run_all.py` — ejecuta 1→2→3 con un comando y verifica repetibilidad.

Contrato compartido: `common.py` (carga MT5, sesiones, CSV/JSON) y `london_ny_core.py` (definiciones congeladas). Salidas: `reports/london_ny_replay/{d1_references.csv, d1_references.json, h4_fvgs.csv, h4_contacts.csv, h4_fvgs.json, sessions.csv, summary.json, run_report.json}`.

Comando exacto:

```
cd C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0
.venv\Scripts\python.exe tools/london_ny/run_all.py --repeat
```

## Cobertura y reloj

Historial completo disponible en MT5 (FundedNext-Server 3), sin tapa de fecha: D1 754 velas desde `1704067200`, H4 4.514 desde `1704139200`, M15 72.031 desde `1704150000` (epochs broker). Huecos: 155 (D1/H4) y 171 (M15). Se descartó la vela abierta. Sesiones: 757 días hábiles.

Evidencia fechada de offset: solo `2026-11-23` y `2026-11-24` con `+7200 s` en los `freshness_report.json` publicados; tick actual también da `+7200 s`. **Primarias: 2 sesiones verificadas.** Las otras 755 se calculan con `+2` y se etiquetan `exploratory`, no entran en las tasas primarias.

Cortes: Londres 08:00 Europe/London y Nueva York 08:00 America/New_York, convertidos por `ZoneInfo` (BST/GMT, EDT/EST). Horas se guardan en epoch real UTC y en reloj broker (`+7200 s`); Ecuador `America/Guayaquil`. Los datos de sesiones no verificadas históricamente quedan fuera de la estadística primaria.

## Reglas congeladas

- Primera vela: la primera M15 **después** de la vela de apertura; la vela en el corte no se usa.
- Outcome FVG: `REJECTION` = cierre a favor hasta una anchura fuera del borde; `PENETRATION` = cierre dentro de la zona; `INVALIDATION` = cierre más allá del borde lejano; `NO_TOUCH` = fuera de esa banda. Una vela que abarca ambos bordes es `AMBIGUOUS`.
- NY: `SUSTAINED` si los 4 cierres M15 de la primera hora siguen del lado de la reacción de Londres; `REVERSED` si algún cierre supera el borde lejano; si no, `RANGE`. `RETEST` = cierre posterior que toca el nivel roto y cierra del lado roto.
- D1 overlap es contexto: solo zonas conocibles y activas en el corte; PDH/PDL y swings se guardan como referencias separadas.

## Checklist por sesión y agregados

`sessions.csv` contiene las seis respuestas por sesión con cada campo `q1…q6`, hora de corte, `verified`, cobertura y registrar break/retest.

- Sesiones primarias 2; exploratorias 755. Cobertura completa 751; incompleta 6; sin FVG en la apertura de Londres 625.
- Londres: `REJECTION` 35/757, `INVALIDATION` 15, `AMBIGUOUS` 44, `INCOMPLETE` 36, `UNRESOLVED` 2, `NO_FVG_AT_OPEN` 625 (conteos globales; las tasas primarias se calculan solo sobre las 2 verificadas).
- NY global: `SUSTAINED` 78, `REVERSED` 28, `RANGE` 26, `UNAVAILABLE` 625.
- Primarias: NY `SUSTAINED` 1/2, `REVERSED` 0/2, retest 0/2; Londres `REJECTION` 0/2 y ambigüedad 0/2. Sin solapamiento D1 activo: `SUSTAINED` 1/1; con solapamiento: n=0. Muestra demasiado pequeña: sin inferencia.
- Fechas posteriores al 2025-07-01 (366 sesiones, exploratorias): `SUSTAINED` 44/366 = 0.120 [0.091, 0.158]; `REVERSED` 14/366 = 0.038 [0.023, 0.063]. No son datos frescos: esas fechas ya se inspeccionaron en estudios previos.

## Ejemplos 23–24 nov (verificadas)

- **23 nov:** PDH 1.57442 / PDL 1.56946, sin FVG confirmada en la apertura de Londres. Caja M15 1.57345–1.57445. Rango de Londres hasta NY 1.56934–1.57466. Primer cierre NY 1.57126 → `BELOW_BOX`, dentro del rango; FVG no disponible; veredicto `UNAVAILABLE`. Cobertura completa.
- **24 nov:** PDH 1.57542 / PDL 1.56389, FVG `z_f530e529a6f2` confirmada. Caja M15 1.56561–1.56645. Rango de Londres 1.56561–1.57081. Primer cierre NY 1.56997 → `ABOVE_BOX`, dentro del rango y `BELOW_FVG`; primera hora `SUSTAINED`. Cobertura completa.

Los ejemplos completos con timestamps están en `run_report.json` → `nov_23_24_examples` y en `sessions.csv`.

## Verificación

- `pytest test_london_ny.py -q` → 8 passed (cortes DST, primera vela, ID estable, clasificación de cierre, resultados direccionales, ambigüedad intrabarra, retest, veredicto).
- `run_all.py --repeat` → hashes idénticos en las 7 salidas, `repeatable: true`.
- Suite completa (excluyendo `test_ny_box_v4.py`, fallo de importación ajeno) → 272 passed, 1 warning.
- No se detectó ninguna vela ni zona entrando a una decisión antes de su cierre o confirmación: las consultas usan `time + periodo <= ahora` y los cortes usan `confirm <= cut`.

## Qué sostuvo y qué queda incierto

Sostuvo: la ejecución reproducible de los cuatro scripts sobre todo el historial, la separación de tipos D1, la detección de FVG H4 con tres velas contiguas, y el manejo explícito de ambigüedad y huecos. Incierto: con solo 2 sesiones verificadas no hay evidencia para estimar tasas primarias; la mayoría de las sesiones no tiene FVG en la apertura de Londres y las comparaciones por solapamiento D1 son n=0 o n=1. La comparación de fechas posteriores es exploratoria.

Para el siguiente estudio conviene separar, en la apertura de Nueva York, los niveles ya conocibles: PDH/PDL, swings D1 confirmados, FVG/OB D1 activas, rango de Londres hasta el corte y la reacción FVG ya confirmada. El análisis M15/M5, volumen, entradas, stops y targets queda para otra fase.
