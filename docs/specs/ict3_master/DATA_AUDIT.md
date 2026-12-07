# Auditoría de datos ICT 3.0

## Alcance

Auditoría de los archivos públicos presentes en este worktree. No se conectó a
MT5, no se leyeron credenciales y no se validó un feed privado.

## Dataset público Dukascopy

`datasets/eurusd_dukascopy_20y/` contiene datos bid OHLC de EURUSD:

| Marco | Conteo documentado | Cobertura documentada |
| --- | ---: | --- |
| D1 | 6.258 | 2006-01-01 a 2025-12-31 |
| H4 | 32.133 | 2006-01-01 a 2025-12-31 |
| H1 | 124.377 | 2006-01-01 a 2025-12-31 |

Columnas: `time,open,high,low,close`.

Fuente declarada: Dukascopy mediante `dukascopy-node`. No es un export MT5 y no
incluye M15.

## Integridad verificada el 2026-12-07

El manifiesto `SHA256SUMS` existe, pero los tres hashes calculados sobre los CSV
actuales no coinciden con él. Por tanto:

- los conteos y la cobertura documentada pueden citarse;
- la integridad criptográfica del dataset no puede darse por verificada;
- el manifiesto debe regenerarse o explicarse antes de usar los hashes como
  control de restauración.

## Cobertura M15

No se encontró un dataset raw MT5 M15 completo, con manifest de broker, símbolo,
zona horaria, primer/último cierre, huecos y duplicados. Los snapshots de
resultado no sustituyen una fuente histórica reproducible.

## Gate de datos

`INSUFFICIENT_EVIDENCE`.

Antes de una afirmación cuantitativa se requiere:

1. export MT5 M15 con procedencia y cuenta/feed declarados;
2. inventario D1/H4/H1/M15 con conteos, timestamps, huecos y exclusiones;
3. metadatos de símbolo, precisión, tick y sesión;
4. manifest SHA-256 recalculado sobre archivos restaurables;
5. replay offline determinista sin conexión MT5 activa.
