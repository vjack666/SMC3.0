# Auditoría de datos ICT 3.0

**Corte original:** 07-12. Consultar [plan](00_PLAN_TRABAJO_ICT3.md) y [estado](IMPLEMENTATION_STATUS.md).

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

## Actualización 09-12-2026

[manifiesto Londres 09-12](../../reports/ict3_london/snapshots/2026-12-09/london_0815/manifest.json): MT5, 31/33, 0 stale declarados, UKOUSD/USOUSD no disponibles. [validación Londres 09-12](../../reports/ict3_london/snapshots/2026-12-09/london_0815/validation.json): PASS estructural y ausencia de dumps OHLC. No equivale a FULL ni sustituye barras reproducibles. Verificar catálogo del broker y equivalencia sin supuestos, mantener 33 como denominador hasta aprobación. Exportar cuatro series cerradas, procedencia, timestamps, precisión, huecos, conteos y SHA-256. No sustituir MT5 por Dukascopy. No se recalcularon hashes de datasets aquí.

## Revisión acotada B4 — paquete MetaQuotes-Demo separado (11-12-2026)

Estado: **PARTIAL; no certificable como segmento B4**. Se reutilizó el handoff
Engram de la revisión M4 anterior; esta revisión no volvió a adquirir datos ni
buscó el recibo de adquisición ausente. El checkout aislado actual está en
`6dd8c7f578047171454886a149c88bf89b539202` y no contiene `repro/`, el paquete,
el fixture ni el archivo histórico, por lo que los resultados siguientes son
antecedentes verificados en esa revisión previa, no una repetición en este
árbol. El archivo principal conserva **0/1.032** segmentos B4 aceptados.

- Paquete separado anclado al commit `50c7d138de7acef7c162a36b755af7ae08a34b57`:
  el manifest y los cuatro CSV D1/H4/H1/M15 concordaron tras normalizar LF/CRLF.
  La adquisición reportó `2026-12-04T20:50:38Z`, terminal build 6368 y
  MetaTrader5 5.0.6231. La API documenta tiempos de apertura UTC, pero eso no
  demuestra qué exportador exacto produjo estos archivos ni autentica la cadena
  de adquisición.
- La declaración del manifest para `extract_mt5_data.py` es 10.268 bytes,
  SHA-256 `ad13e5b64db670ba1d03778ef02fd1f40e45a0bea9b2d86e511bbdd0dd1d3da3`;
  el blob Git fijado mide 10.265 bytes, SHA-256
  `4af26545e535df2e116ffb7cd3666a07c08928133f675974ec1a86b3c0151e9b`.
  La normalización LF/CRLF no explica la diferencia. El código revisado usa
  `copy_rates_range` y conserva `rate['time']`; no se atribuye el productor
  exacto ni se intenta adivinarlo.
- En el corte candidato `2026-12-03 08:15 UTC`, la revisión previa encontró 40
  barras nominalmente cerradas por marco. En M15, apertura 08:00Z y cierre
  1.08189 fue válida; se excluyó la barra que abre exactamente a las 08:15Z.
  El escenario alternativo de desplazamiento +2h no se adopta. Se observaron
  ocho huecos nominales D1 y uno H4; H1 y M15 no tuvieron huecos en la muestra.
  Sin calendario versionado del servidor, no se pueden clasificar ni dispensar
  esos huecos.
- El fixture `reports/M4_mt5_package_boundary_fixture_20261203.json` se usó en
  el handoff previo solo como fixture de frontera de reloj codificado para el
  motor aislado. No es certificación B4, replay de estrategia, evidencia live
  ni dato para gráficos certificados.

**Único comprobante pendiente:** un recibo autoritativo de adquisición que
vincule la invocación con el exportador exacto (bytes/hash) y los CSV de este
paquete, e identifique la versión del calendario MetaQuotes-Demo aplicable
para clasificar los gaps. Hasta recibirlo, el paquete solo puede apoyar una
prueba de frontera etiquetada; no se eleva ningún segmento B4.
