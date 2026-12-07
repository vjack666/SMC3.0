# US30 — ICT 3.0 · apertura Nueva York 2026-12-01

> Salida real de `ict.ict_chart`, revisión `f453bf2a9d35997cec774048a7ead25237399ac9`. Modo: **OBSERVE_ONLY_NO_ORDER**. Sin autorización de operación.

## Sesión y corte

- Apertura configurada: 08:00 America/New_York = 2026-12-01T13:00:00+00:00 UTC = 2026-12-01T08:00:00-05:00 Ecuador = 2026-12-01T15:00:00Z reloj MT5.
- Corte: 08:15 America/New_York = 2026-12-01T13:15:00+00:00 UTC = 2026-12-01T08:15:00-05:00 Ecuador = 2026-12-01T15:15:00Z reloj MT5.
- Offset del broker: `7200` s. Los epochs nativos del motor están en reloj MT5.

## Primera M15 cerrada verificada

- M15 #1: abre 2026-12-01T13:00:00Z (real UTC), cierra 2026-12-01T13:15:00Z; O 50931.42 H 50940.92 L 50848.42 C 50861.92; finalizada=True.
- Rango inicial de Nueva York: rango inicial 08:00-08:15: low=50848.42, high=50940.92.
- Estado de la prueba: `VERIFIED`; motor: `CUTOFF_CONFIRMED`.

## Estructura y eventos del motor

- Régimen D1/H4/H1/M15: D1=BEARISH, H4=BULLISH, H1=BEARISH, M15=BEARISH
- Sesgo `BEARISH`, estado `WAIT_CONTEXT`, motivo `h4_against_short`.
- Eventos ICT3: 6; POI/zonas: poi=692, marks=140.
- `asof` real UTC: `2026-12-01T13:15:00Z`; última M15 cerrada real UTC: `2026-12-01T13:15:00Z`.
- No se inventa lifecycle por zona; no se usan velas posteriores al corte.

## Grafo de trading ICT3-CONT-v1

Regla ejecutada en modo `OBSERVE_ONLY_NO_ORDER`; reporta el primer requisito pendiente y nunca autoriza órdenes.
- Evento `evt_e6a233b0e3e0de05`: CLOSED; siguiente comprobación `ninguna`; motivo `POI_INVALID`; etapas completas=0.
- Evento `evt_0c42998669a6dcf9`: CLOSED; siguiente comprobación `ninguna`; motivo `ACCEPTANCE_LOST`; etapas completas=0.
- Evento `evt_2fd96a1bb79fe7d8`: WAIT; siguiente comprobación `defense`; motivo `DEFENSE_NOT_CONFIRMED_M5`; etapas completas=5.
- Evento `evt_7fbbcb94da8f7901`: CLOSED; siguiente comprobación `ninguna`; motivo `ACCEPTANCE_LOST`; etapas completas=0.
- Evento `evt_890972c7852f7b6e`: CLOSED; siguiente comprobación `ninguna`; motivo `EXPANSION_NO_ENTRY`; etapas completas=0.
- Evento `evt_ea8b84cff1d52005`: WAIT; siguiente comprobación `poi`; motivo `CAUSAL_POI_NOT_CONFIRMED`; etapas completas=2.

## Procedencia del snapshot

- `decision_trace` procede del motor ICT3 y conserva la identidad de cada evento al corte.
- GRAFO_TRADING.md conserva casos consultables; la regla ejecutable no altera las velas ni usa esos casos como evidencia.

