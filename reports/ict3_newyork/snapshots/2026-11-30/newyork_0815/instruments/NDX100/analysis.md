# NDX100 — ICT 3.0 · apertura Nueva York 2026-11-30

> Salida real de `ict.ict_chart`, revisión `f453bf2a9d35997cec774048a7ead25237399ac9`. Modo: **OBSERVE_ONLY_NO_ORDER**. Sin autorización de operación.

## Sesión y corte

- Apertura configurada: 08:00 America/New_York = 2026-11-30T13:00:00+00:00 UTC = 2026-11-30T08:00:00-05:00 Ecuador = 2026-11-30T15:00:00Z reloj MT5.
- Corte: 08:15 America/New_York = 2026-11-30T13:15:00+00:00 UTC = 2026-11-30T08:15:00-05:00 Ecuador = 2026-11-30T15:15:00Z reloj MT5.
- Offset del broker: `7200` s. Los epochs nativos del motor están en reloj MT5.

## Primera M15 cerrada verificada

- M15 #1: abre 2026-11-30T13:00:00Z (real UTC), cierra 2026-11-30T13:15:00Z; O 26992.86 H 26998.37 L 26949.23 C 26958.61; finalizada=True.
- Rango inicial de Nueva York: rango inicial 08:00-08:15: low=26949.23, high=26998.37.
- Estado de la prueba: `VERIFIED`; motor: `CUTOFF_CONFIRMED`.

## Estructura y eventos del motor

- Régimen D1/H4/H1/M15: D1=BULLISH, H4=BULLISH, H1=BEARISH, M15=BULLISH
- Sesgo `BULLISH`, estado `WAIT_CONTEXT`, motivo `h1_opposes_long`.
- Eventos ICT3: 6; POI/zonas: poi=685, marks=128.
- `asof` real UTC: `2026-11-30T13:15:00Z`; última M15 cerrada real UTC: `2026-11-30T13:15:00Z`.
- No se inventa lifecycle por zona; no se usan velas posteriores al corte.

