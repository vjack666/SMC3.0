# CADCHF — ICT 3.0 · apertura Nueva York 2026-12-01

> Salida real de `ict.ict_chart`, revisión `f453bf2a9d35997cec774048a7ead25237399ac9`. Modo: **OBSERVE_ONLY_NO_ORDER**. Sin autorización de operación.

## Sesión y corte

- Apertura configurada: 08:00 America/New_York = 2026-12-01T13:00:00+00:00 UTC = 2026-12-01T08:00:00-05:00 Ecuador = 2026-12-01T15:00:00Z reloj MT5.
- Corte: 08:15 America/New_York = 2026-12-01T13:15:00+00:00 UTC = 2026-12-01T08:15:00-05:00 Ecuador = 2026-12-01T15:15:00Z reloj MT5.
- Offset del broker: `7200` s. Los epochs nativos del motor están en reloj MT5.

## Primera M15 cerrada verificada

- M15 #1: abre 2026-12-01T13:00:00Z (real UTC), cierra 2026-12-01T13:15:00Z; O 0.59094 H 0.5915 L 0.59081 C 0.59145; finalizada=True.
- Rango inicial de Nueva York: rango inicial 08:00-08:15: low=0.59081, high=0.5915.
- Estado de la prueba: `VERIFIED`; motor: `CUTOFF_CONFIRMED`.

## Estructura y eventos del motor

- Régimen D1/H4/H1/M15: D1=BULLISH, H4=BEARISH, H1=BULLISH, M15=BULLISH
- Sesgo `BULLISH`, estado `WAIT_CONTEXT`, motivo `h4_against_long`.
- Eventos ICT3: 6; POI/zonas: poi=559, marks=120.
- `asof` real UTC: `2026-12-01T13:15:00Z`; última M15 cerrada real UTC: `2026-12-01T13:15:00Z`.
- No se inventa lifecycle por zona; no se usan velas posteriores al corte.

## Grafo de trading ICT3-CONT-v1

Regla ejecutada en modo `OBSERVE_ONLY_NO_ORDER`; reporta el primer requisito pendiente y nunca autoriza órdenes.
- Evento `evt_5995a2a1394bff0b`: CLOSED; siguiente comprobación `ninguna`; motivo `POI_INVALID`; etapas completas=0.
- Evento `evt_55fb6291f5a5558f`: CLOSED; siguiente comprobación `ninguna`; motivo `ACCEPTANCE_LOST`; etapas completas=0.
- Evento `evt_b878852563eb8ee5`: CLOSED; siguiente comprobación `ninguna`; motivo `ACCEPTANCE_LOST`; etapas completas=0.
- Evento `evt_cf8146dab759fdfd`: CLOSED; siguiente comprobación `ninguna`; motivo `POI_INVALID`; etapas completas=0.
- Evento `evt_45f36fd1bfc6454a`: CLOSED; siguiente comprobación `ninguna`; motivo `ACCEPTANCE_LOST`; etapas completas=0.
- Evento `evt_5c4faeec4d5f3518`: WAIT; siguiente comprobación `retest`; motivo `RETEST_NOT_OBSERVED`; etapas completas=3.

## Procedencia del snapshot

- `decision_trace` procede del motor ICT3 y conserva la identidad de cada evento al corte.
- GRAFO_TRADING.md conserva casos consultables; la regla ejecutable no altera las velas ni usa esos casos como evidencia.

