# NZDJPY — ICT 3.0 · apertura Nueva York 2026-12-01

> Salida real de `ict.ict_chart`, revisión `f453bf2a9d35997cec774048a7ead25237399ac9`. Modo: **OBSERVE_ONLY_NO_ORDER**. Sin autorización de operación.

## Sesión y corte

- Apertura configurada: 08:00 America/New_York = 2026-12-01T13:00:00+00:00 UTC = 2026-12-01T08:00:00-05:00 Ecuador = 2026-12-01T15:00:00Z reloj MT5.
- Corte: 08:15 America/New_York = 2026-12-01T13:15:00+00:00 UTC = 2026-12-01T08:15:00-05:00 Ecuador = 2026-12-01T15:15:00Z reloj MT5.
- Offset del broker: `7200` s. Los epochs nativos del motor están en reloj MT5.

## Primera M15 cerrada verificada

- M15 #1: abre 2026-12-01T13:00:00Z (real UTC), cierra 2026-12-01T13:15:00Z; O 87.032 H 87.039 L 86.997 C 87.025; finalizada=True.
- Rango inicial de Nueva York: rango inicial 08:00-08:15: low=86.997, high=87.039.
- Estado de la prueba: `VERIFIED`; motor: `CUTOFF_CONFIRMED`.

## Estructura y eventos del motor

- Régimen D1/H4/H1/M15: D1=BULLISH, H4=BULLISH, H1=BULLISH, M15=BEARISH
- Sesgo `BULLISH`, estado `OBSERVABLE_SETUP`, motivo `ok`.
- Eventos ICT3: 5; POI/zonas: poi=608, marks=121.
- `asof` real UTC: `2026-12-01T13:15:00Z`; última M15 cerrada real UTC: `2026-12-01T13:15:00Z`.
- No se inventa lifecycle por zona; no se usan velas posteriores al corte.

## Grafo de trading ICT3-CONT-v1

Regla ejecutada en modo `OBSERVE_ONLY_NO_ORDER`; reporta el primer requisito pendiente y nunca autoriza órdenes.
- Evento `evt_f59825fea3872c48`: WAIT; siguiente comprobación `poi`; motivo `CAUSAL_POI_NOT_CONFIRMED`; etapas completas=2.
- Evento `evt_dd3389f7a331d54c`: CLOSED; siguiente comprobación `ninguna`; motivo `POI_INVALID`; etapas completas=0.
- Evento `evt_dcf71366715ec2fd`: CLOSED; siguiente comprobación `ninguna`; motivo `POI_INVALID`; etapas completas=0.
- Evento `evt_4cf51b4f25c0bf6f`: CLOSED; siguiente comprobación `ninguna`; motivo `ACCEPTANCE_LOST`; etapas completas=0.
- Evento `evt_a5ea7ba17f96fbf7`: WAIT; siguiente comprobación `poi`; motivo `CAUSAL_POI_NOT_CONFIRMED`; etapas completas=2.

## Procedencia del snapshot

- `decision_trace` procede del motor ICT3 y conserva la identidad de cada evento al corte.
- GRAFO_TRADING.md conserva casos consultables; la regla ejecutable no altera las velas ni usa esos casos como evidencia.

