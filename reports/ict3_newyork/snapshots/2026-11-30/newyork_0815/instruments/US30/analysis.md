# US30 — ICT 3.0 · apertura Nueva York 2026-11-30

> Salida real de `ict.ict_chart`, revisión `f453bf2a9d35997cec774048a7ead25237399ac9`. Modo: **OBSERVE_ONLY_NO_ORDER**. Sin autorización de operación.

## Sesión y corte

- Apertura configurada: 08:00 America/New_York = 2026-11-30T13:00:00+00:00 UTC = 2026-11-30T08:00:00-05:00 Ecuador = 2026-11-30T15:00:00Z reloj MT5.
- Corte: 08:15 America/New_York = 2026-11-30T13:15:00+00:00 UTC = 2026-11-30T08:15:00-05:00 Ecuador = 2026-11-30T15:15:00Z reloj MT5.
- Offset del broker: `7200` s. Los epochs nativos del motor están en reloj MT5.

## Primera M15 cerrada verificada

- M15 #1: abre 2026-11-30T13:00:00Z (real UTC), cierra 2026-11-30T13:15:00Z; O 50931.62 H 50949.92 L 50907.42 C 50925.92; finalizada=True.
- Rango inicial de Nueva York: rango inicial 08:00-08:15: low=50907.42, high=50949.92.
- Estado de la prueba: `VERIFIED`; motor: `CUTOFF_CONFIRMED`.

## Estructura y eventos del motor

- Régimen D1/H4/H1/M15: D1=BEARISH, H4=BULLISH, H1=BEARISH, M15=BULLISH
- Sesgo `BEARISH`, estado `WAIT_CONTEXT`, motivo `h4_against_short`.
- Eventos ICT3: 7; POI/zonas: poi=690, marks=138.
- `asof` real UTC: `2026-11-30T13:15:00Z`; última M15 cerrada real UTC: `2026-11-30T13:15:00Z`.
- No se inventa lifecycle por zona; no se usan velas posteriores al corte.

